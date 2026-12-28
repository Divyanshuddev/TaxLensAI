import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.workflow import TAX_LENS_GRAPH
from app.calculations.engine import q2, to_decimal
from app.core.database import SessionLocal
from app.core.security import utcnow
from app.integrations.storage import storage
from app.models.audit import AnalysisJob, AuditFinding, AuditResult, CalculationRecord, EvidenceReference
from app.models.bills import Bill, BillDocument, BillItem, ExtractedField, TaxComponent
from app.models.knowledge import GovernmentRule, RuleVersion
from app.models.platform import Notification
from app.ocr.pipeline import extract_document
from app.services.subscription_service import record_usage

logger = logging.getLogger(__name__)

# In-process SSE broadcaster keyed by job_id (also backed by DB stage_history for refresh recovery)
_JOB_QUEUES: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}


def _publish(job_id: str, event: dict[str, Any]) -> None:
    for loop, q in list(_JOB_QUEUES.get(job_id, [])):
        try:
            loop.call_soon_threadsafe(q.put_nowait, event)
        except Exception:
            pass


def _update_job_stage(
    db: Session,
    job: AnalysisJob,
    stage_index: int,
    stage: str,
    message: str,
    status: str = "running",
) -> None:
    history = list(job.stage_history or [])
    history.append(
        {
            "stage_index": stage_index,
            "stage": stage,
            "message": message,
            "timestamp": utcnow().isoformat(),
        }
    )
    job.stage_index = stage_index
    job.current_stage = stage
    job.progress_percent = min(100, int(stage_index * 100 / max(1, job.total_stages)))
    job.stage_history = history
    job.status = status
    db.commit()
    _publish(
        job.id,
        {
            "job_id": job.id,
            "status": status,
            "stage_index": stage_index,
            "total_stages": job.total_stages,
            "stage": stage,
            "progress_percent": job.progress_percent,
            "message": message,
        },
    )


def run_analysis_job(job_id: str, allow_external_ai: bool = False, language: str = "en") -> None:
    """Execute genuine multi-stage document extraction + LangGraph 8-agent audit pipeline."""
    db = SessionLocal()
    try:
        job = db.get(AnalysisJob, job_id)
        if not job or job.cancel_requested:
            return
        bill = db.get(Bill, job.bill_id)
        if not bill:
            job.status = "failed"
            job.error_message = "Bill record not found."
            db.commit()
            return

        job.started_at = utcnow()
        bill.status = "processing"
        db.commit()

        # Stage 1 & 2: Load & enhance document
        doc = db.scalar(select(BillDocument).where(BillDocument.bill_id == bill.id).order_by(desc(BillDocument.created_at)))
        raw_text = ""
        blocks: list[dict[str, Any]] = []
        ocr_engine = "none"

        if doc:
            _update_job_stage(db, job, 1, "uploading_document", "Loaded private document record for verification")
            if job.cancel_requested:
                _cancel_job(db, job, bill)
                return
            _update_job_stage(db, job, 2, "enhancing_document", "Preparing document pages and checking image sharpness")

            if not doc.raw_ocr_text:
                try:
                    file_bytes = storage.get_bytes(doc.storage_key, doc.storage_backend)
                    _update_job_stage(db, job, 3, "extracting_text", "Running PyMuPDF / OCR text extraction pipeline")
                    ext = extract_document(file_bytes, doc.content_type)
                    doc.raw_ocr_text = ext.full_text
                    doc.page_count = ext.page_count
                    doc.ocr_engine_used = ext.ocr_engine_used
                    doc.blur_score = Decimal(str(ext.blur_score)) if ext.blur_score is not None else None
                    doc.is_blurry = ext.is_blurry
                    doc.preprocessing_metadata = {
                        **(ext.preprocessing_metadata or {}),
                        "warnings": ext.warnings,
                        "blocks_count": len(ext.blocks),
                        "blocks": [{"text": b.text, "page_number": b.page_number, "bbox": b.bbox} for b in ext.blocks[:500]],
                    }
                    db.commit()
                except Exception as exc:
                    logger.exception("Document extraction error for job %s", job_id)
                    doc.raw_ocr_text = ""
                    doc.ocr_engine_used = f"error:{type(exc).__name__}"
                    db.commit()
            else:
                _update_job_stage(db, job, 3, "extracting_text", "Reusing cached document text extraction")

            raw_text = doc.raw_ocr_text or ""
            ocr_engine = doc.ocr_engine_used or "none"
            blocks = (doc.preprocessing_metadata or {}).get("blocks", [])
        else:
            _update_job_stage(db, job, 3, "extracting_text", "Analyzing manually supplied bill fields")

        if job.cancel_requested:
            _cancel_job(db, job, bill)
            return

        # Prepare manual overrides so edits are always honored!
        overrides: dict[str, Any] = {
            "category": bill.category,
            "category_user_override": bill.category_user_override,
            "is_specified_premises": bill.is_specified_premises,
            "is_tax_inclusive": bill.is_tax_inclusive,
        }
        for field in (
            "merchant_name", "merchant_address", "merchant_gstin", "invoice_number",
            "transaction_state", "payment_method", "subtotal", "discount_total",
            "taxable_value", "cgst_total", "sgst_total", "utgst_total", "igst_total",
            "cess_total", "service_charge", "convenience_fee", "delivery_charge",
            "packaging_charge", "government_duties", "additional_charges",
            "rounding_adjustment", "grand_total", "amount_paid",
        ):
            val = getattr(bill, field)
            if val is not None:
                overrides[field] = val
        if bill.invoice_date is not None:
            overrides["invoice_date"] = bill.invoice_date.isoformat()

        existing_items = [
            {
                "name": it.name,
                "item_type": it.item_type,
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "mrp": it.mrp,
                "discount_amount": it.discount_amount,
                "taxable_value": it.taxable_value,
                "hsn_code": it.hsn_code,
                "sac_code": it.sac_code,
                "declared_gst_rate": it.declared_gst_rate,
                "cgst_amount": it.cgst_amount,
                "sgst_amount": it.sgst_amount,
                "utgst_amount": it.utgst_amount,
                "igst_amount": it.igst_amount,
                "cess_amount": it.cess_amount,
                "line_total": it.line_total,
                "confidence": it.confidence,
                "page_number": it.page_number,
                "bbox": it.bbox,
            }
            for it in bill.items
        ]

        def progress_cb(idx: int, stage: str, msg: str) -> None:
            _update_job_stage(db, job, idx, stage, msg)

        result_state = TAX_LENS_GRAPH.invoke(
            {
                "bill_id": bill.id,
                "user_id": bill.user_id,
                "db": db,
                "allow_external_ai": bool(allow_external_ai and bill.allow_external_ai),
                "language": language,
                "raw_text": raw_text,
                "blocks": blocks,
                "ocr_engine": ocr_engine,
                "existing_bill_overrides": overrides,
                "existing_items": existing_items,
                "progress_cb": progress_cb,
                "tokens_used": 0,
                "estimated_cost_usd": 0.0,
            }
        )

        if job.cancel_requested:
            _cancel_job(db, job, bill)
            return

        doc_intel = result_state["doc_intel"]
        cls = result_state["classification"]
        calc = result_state["calculations"]
        ev_out = result_state["evidence_validation"]
        final = result_state["final_report"]

        # Persist extracted values back to Bill without overwriting explicit manual corrections
        if not bill.category_user_override:
            bill.category = cls.category
            bill.category_confidence = Decimal(str(cls.confidence))
        for fname in ("merchant_name", "merchant_address", "merchant_gstin", "invoice_number", "transaction_state", "payment_method"):
            if getattr(bill, fname) is None and getattr(doc_intel, fname) is not None:
                setattr(bill, fname, getattr(doc_intel, fname))
        if bill.invoice_date is None and doc_intel.invoice_date:
            from datetime import date as dt_date

            try:
                bill.invoice_date = dt_date.fromisoformat(doc_intel.invoice_date)
            except ValueError:
                pass
        for fname in (
            "subtotal", "discount_total", "taxable_value", "cgst_total", "sgst_total",
            "utgst_total", "igst_total", "cess_total", "service_charge", "convenience_fee",
            "delivery_charge", "packaging_charge", "government_duties", "additional_charges",
            "rounding_adjustment", "grand_total", "amount_paid",
        ):
            if getattr(bill, fname) is None and getattr(doc_intel, fname) is not None:
                setattr(bill, fname, getattr(doc_intel, fname))
        bill.is_tax_inclusive = bill.is_tax_inclusive or doc_intel.is_tax_inclusive

        # Persist parsed line items if none already stored
        if not bill.items and doc_intel.items:
            for idx, it in enumerate(doc_intel.items):
                db.add(
                    BillItem(
                        bill_id=bill.id,
                        line_order=idx,
                        name=it.name,
                        item_type=it.item_type,
                        quantity=it.quantity,
                        unit_price=it.unit_price,
                        mrp=it.mrp,
                        discount_amount=it.discount_amount,
                        taxable_value=it.taxable_value,
                        hsn_code=it.hsn_code,
                        sac_code=it.sac_code,
                        declared_gst_rate=it.declared_gst_rate,
                        line_total=it.line_total,
                        confidence=Decimal(str(it.confidence)),
                        page_number=it.page_number,
                        bbox=it.bbox,
                        manually_corrected=False,
                    )
                )

        # Replace non-manual extracted fields for traceability
        from app.ocr.parser import parse_invoice_text
        from app.ocr.pipeline import TextBlock

        parsed_full = parse_invoice_text(
            raw_text,
            [TextBlock(text=b["text"], page_number=b["page_number"], bbox=b["bbox"]) for b in blocks],
        )
        existing_manual = {f.field_name for f in bill.extracted_fields if f.manually_corrected}
        for old_f in list(bill.extracted_fields):
            if not old_f.manually_corrected:
                db.delete(old_f)
        for fd in parsed_full.get("fields", []):
            if fd["field_name"] in existing_manual:
                continue
            db.add(
                ExtractedField(
                    bill_id=bill.id,
                    field_name=fd["field_name"],
                    original_text=fd["original_text"],
                    normalized_value=fd["normalized_value"],
                    confidence=Decimal(str(fd["confidence"])),
                    page_number=fd["page_number"],
                    bbox=fd["bbox"],
                    extraction_method=fd["extraction_method"],
                    needs_confirmation=fd["needs_confirmation"],
                )
            )

        # Replace tax components
        for old_tc in list(bill.tax_components):
            db.delete(old_tc)
        for ttype, amt in (
            ("CGST", calc["actual_cgst"]),
            ("SGST", calc["actual_sgst"]),
            ("UTGST", calc["actual_utgst"]),
            ("IGST", calc["actual_igst"]),
            ("CESS", calc["actual_cess"]),
        ):
            if amt and amt > 0:
                db.add(
                    TaxComponent(
                        bill_id=bill.id,
                        tax_type=ttype,
                        taxable_amount=calc["taxable_value"],
                        tax_amount=amt,
                        source="actual",
                    )
                )

        # Save versioned AuditResult
        prev_ver = db.scalar(
            select(AuditResult.version).where(AuditResult.bill_id == bill.id).order_by(desc(AuditResult.version))
        ) or 0
        audit = AuditResult(
            bill_id=bill.id,
            job_id=job.id,
            version=prev_ver + 1,
            amount_paid=bill.amount_paid or bill.grand_total,
            expected_payable=calc["expected_payable"] or calc["arithmetic"]["expected_with_rounding"],
            actual_tax_total=calc["actual_tax_total"],
            expected_tax_total=calc["expected_tax_total"],
            confirmed_discrepancy=final.confirmed_discrepancy,
            potential_discrepancy=final.potential_discrepancy,
            total_findings=len(ev_out.validated_findings),
            evidence_coverage_percent=final.evidence_coverage_percent,
            compliance_assessment=final.compliance_assessment,
            summary_en=final.summary_en,
            summary_hi=final.summary_hi,
            recommended_next_steps=final.recommended_next_steps,
            limitations=final.limitations,
            category_coverage_status=cls.coverage_status,
            ai_mode=result_state.get("ai_mode", "deterministic_only"),
        )
        db.add(audit)
        db.flush()

        db.add(
            CalculationRecord(
                audit_result_id=audit.id,
                bill_id=bill.id,
                formula_name="invoice_reconciliation_and_gst_check",
                inputs_json={
                    "category": cls.category,
                    "taxable_value": str(calc["taxable_value"]),
                    "grand_total": str(calc["grand_total"]),
                    "expected_rate": str(calc["expected_rate_percent"]),
                },
                outputs_json={
                    "actual_tax_total": str(calc["actual_tax_total"]),
                    "expected_tax_total": str(calc["expected_tax_total"]),
                    "expected_payable": str(calc["expected_payable"]),
                    "confirmed_discrepancy": str(final.confirmed_discrepancy),
                    "potential_discrepancy": str(final.potential_discrepancy),
                },
                steps_json=calc["arithmetic"] and [{"arithmetic": {k: str(v) for k, v in calc["arithmetic"].items()}}] or [],
            )
        )

        # Build lookup for rule evidence linking
        all_rule_codes = {code for f in ev_out.validated_findings for code in f.evidence_rule_codes}
        rules_by_code = {}
        if all_rule_codes:
            for r in db.scalars(select(GovernmentRule).where(GovernmentRule.code.in_(all_rule_codes))).all():
                rules_by_code[r.code] = r

        for pf in ev_out.validated_findings:
            finding = AuditFinding(
                audit_result_id=audit.id,
                bill_id=bill.id,
                finding_code=pf.finding_code,
                finding_type=pf.finding_type,
                status=pf.status,
                severity=pf.severity,
                title=pf.title,
                explanation_en=pf.explanation_en,
                explanation_hi=pf.explanation_hi,
                actual_amount=q2(to_decimal(pf.actual_amount)) if pf.actual_amount is not None else None,
                expected_amount=q2(to_decimal(pf.expected_amount)) if pf.expected_amount is not None else None,
                discrepancy_amount=q2(to_decimal(pf.discrepancy_amount)) if pf.discrepancy_amount is not None else None,
                page_number=pf.page_number,
                bbox=pf.bbox,
                calculation_steps=pf.calculation_steps,
                recommended_action=pf.recommended_action,
            )
            db.add(finding)
            db.flush()

            for code in pf.evidence_rule_codes:
                rule = rules_by_code.get(code)
                if not rule:
                    continue
                rv = db.scalar(
                    select(RuleVersion)
                    .where(RuleVersion.rule_id == rule.id)
                    .order_by(desc(RuleVersion.version_number))
                )
                db.add(
                    EvidenceReference(
                        finding_id=finding.id,
                        rule_id=rule.id,
                        rule_version_id=rv.id if rv else None,
                        source_title=rule.title,
                        notification_number=rule.notification_number,
                        issuing_authority=rule.issuing_authority,
                        official_url=rule.official_url,
                        effective_from=rule.effective_start_date.isoformat(),
                        effective_to=rule.effective_end_date.isoformat() if rule.effective_end_date else None,
                        excerpt=rule.summary_en[:600],
                        verification_status="superseded_warning" if rule.supersession_status == "superseded" else "verified_reference",
                    )
                )

        bill.status = "needs_review" if final.compliance_assessment in {"insufficient_data", "minor_review"} else "analyzed"
        job.status = "completed"
        job.progress_percent = 100
        job.stage_index = job.total_stages
        job.current_stage = "completed"
        job.ai_provider_used = result_state.get("ai_provider_used")
        job.tokens_used = int(result_state.get("tokens_used") or 0)
        job.estimated_cost_usd = Decimal(str(result_state.get("estimated_cost_usd") or 0))
        job.completed_at = utcnow()

        record_usage(db, bill.user_id, "bill_analysis", 1, job.estimated_cost_usd, reference_id=bill.id)
        if job.tokens_used > 0:
            record_usage(db, bill.user_id, "ai_tokens", job.tokens_used, job.estimated_cost_usd, reference_id=bill.id)

        db.add(
            Notification(
                user_id=bill.user_id,
                title=f"Analysis ready: {bill.title}",
                message=f"Assessment: {final.compliance_assessment} | Confirmed discrepancy: ₹{final.confirmed_discrepancy} | Coverage: {final.evidence_coverage_percent}%.",
                kind="warning" if (final.confirmed_discrepancy > 0 or final.potential_discrepancy > 0) else "success",
                link_url=f"/bills/{bill.id}",
            )
        )
        db.commit()

        _publish(
            job.id,
            {
                "job_id": job.id,
                "status": "completed",
                "stage_index": job.total_stages,
                "total_stages": job.total_stages,
                "stage": "completed",
                "progress_percent": 100,
                "message": "Audit report ready",
                "audit_result_id": audit.id,
            },
        )
    except Exception as exc:
        logger.exception("Analysis job %s failed", job_id)
        db.rollback()
        job = db.get(AnalysisJob, job_id)
        if job:
            job.status = "failed"
            job.error_message = f"{type(exc).__name__}: {str(exc)[:300]}"
            job.completed_at = utcnow()
            bill = db.get(Bill, job.bill_id)
            if bill:
                bill.status = "failed"
            db.commit()
            _publish(
                job.id,
                {
                    "job_id": job.id,
                    "status": "failed",
                    "error_message": job.error_message,
                },
            )
    finally:
        db.close()


def _cancel_job(db: Session, job: AnalysisJob, bill: Bill) -> None:
    job.status = "cancelled"
    job.current_stage = "cancelled"
    job.completed_at = utcnow()
    bill.status = "uploaded"
    db.commit()
    _publish(job.id, {"job_id": job.id, "status": "cancelled", "message": "Job cancelled by user."})


async def stream_job_events(job_id: str) -> AsyncGenerator[str, None]:
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()
    entry = (loop, queue)
    _JOB_QUEUES.setdefault(job_id, []).append(entry)
    try:
        # Send immediate snapshot from DB for seamless refresh recovery
        with SessionLocal() as db:
            job = db.get(AnalysisJob, job_id)
            if job:
                snapshot = {
                    "job_id": job.id,
                    "status": job.status,
                    "stage_index": job.stage_index,
                    "total_stages": job.total_stages,
                    "stage": job.current_stage,
                    "progress_percent": job.progress_percent,
                    "stage_history": job.stage_history or [],
                    "error_message": job.error_message,
                }
                yield f"data: {json.dumps(snapshot)}\n\n"
                if job.status in {"completed", "failed", "cancelled"}:
                    return

        while True:
            try:
                evt = await asyncio.wait_for(queue.get(), timeout=15.0)
                yield f"data: {json.dumps(evt)}\n\n"
                if evt.get("status") in {"completed", "failed", "cancelled"}:
                    return
            except TimeoutError:
                # Re-check DB in case worker ran in another thread
                with SessionLocal() as db:
                    job = db.get(AnalysisJob, job_id)
                    if not job:
                        return
                    if job.status in {"completed", "failed", "cancelled"}:
                        yield f"data: {json.dumps({'job_id': job.id, 'status': job.status, 'progress_percent': job.progress_percent, 'stage': job.current_stage, 'error_message': job.error_message})}\n\n"
                        return
                yield ": keepalive\n\n"
    finally:
        listeners = _JOB_QUEUES.get(job_id, [])
        if entry in listeners:
            listeners.remove(entry)
