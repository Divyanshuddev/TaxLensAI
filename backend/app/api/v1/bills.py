import re
import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.calculations.gstin import validate_gstin_structure
from app.core.config import settings
from app.core.database import get_db
from app.core.security import sign_document_token, utcnow, verify_document_token
from app.integrations.storage import storage
from app.models.audit import AnalysisJob, AuditFinding, AuditResult
from app.models.auth import User
from app.models.bills import Bill, BillDocument, BillItem, ExtractedField
from app.ocr.pipeline import (
    ALLOWED_EXTENSIONS,
    check_malicious_payload,
    compute_sha256,
    detect_magic_mime,
    enhance_image,
)
from app.reports.generator import (
    build_bill_report_payload,
    export_bill_csv,
    export_bill_docx,
    export_bill_json,
    export_bill_pdf,
    export_bill_xlsx,
)
from app.repositories.base import get_owned_bill
from app.schemas.bills import (
    AnalysisJobOut,
    AnalyzeRequest,
    AuditFindingOut,
    AuditResultOut,
    BillDetailOut,
    BillDocumentOut,
    BillPatchRequest,
    BillSummaryOut,
)
from app.services.auth_service import log_audit_event
from app.services.job_service import run_analysis_job
from app.services.subscription_service import check_bill_analysis_quota

router = APIRouter(prefix="/bills", tags=["Bills"])


def _safe_filename(name: str) -> str:
    base = Path(name or "document").name
    return re.sub(r"[^A-Za-z0-9._\- ]", "_", base)[:180]


def _serialize_bill_detail(db: Session, bill: Bill, user_id: str) -> BillDetailOut:
    latest_audit = db.scalar(
        select(AuditResult).where(AuditResult.bill_id == bill.id).order_by(desc(AuditResult.version))
    )
    latest_job = db.scalar(
        select(AnalysisJob).where(AnalysisJob.bill_id == bill.id).order_by(desc(AnalysisJob.created_at))
    )
    docs_out = []
    for d in bill.documents:
        tok = sign_document_token(d.id, user_id)
        out = BillDocumentOut.model_validate(d)
        out.signed_url = f"{settings.api_v1_prefix}/bills/{bill.id}/documents/{d.id}/file?token={tok}"
        docs_out.append(out)

    gstin_check = validate_gstin_structure(bill.merchant_gstin).model_dump() if bill.merchant_gstin else None

    return BillDetailOut(
        **{
            k: getattr(bill, k)
            for k in (
                "id", "title", "category", "category_confidence", "category_user_override",
                "merchant_name", "merchant_gstin", "invoice_number", "invoice_date",
                "transaction_state", "grand_total", "amount_paid", "status", "approval_status",
                "duplicate_of_bill_id", "created_at", "updated_at", "merchant_address",
                "billing_period_start", "billing_period_end", "place_of_supply",
                "transaction_location", "customer_info", "payment_method", "currency",
                "is_tax_inclusive", "is_inter_state", "is_specified_premises",
                "subtotal", "discount_total", "taxable_value", "cgst_total", "sgst_total",
                "utgst_total", "igst_total", "cess_total", "service_charge", "convenience_fee",
                "delivery_charge", "packaging_charge", "government_duties", "additional_charges",
                "rounding_adjustment", "allow_external_ai", "notes", "batch_id",
            )
        },
        latest_assessment=latest_audit.compliance_assessment if latest_audit else None,
        confirmed_discrepancy=latest_audit.confirmed_discrepancy if latest_audit else None,
        potential_discrepancy=latest_audit.potential_discrepancy if latest_audit else None,
        evidence_coverage_percent=latest_audit.evidence_coverage_percent if latest_audit else None,
        documents=docs_out,
        items=bill.items,
        extracted_fields=bill.extracted_fields,
        tax_components=bill.tax_components,
        latest_audit=AuditResultOut.model_validate(latest_audit) if latest_audit else None,
        latest_job_id=latest_job.id if latest_job else None,
        gstin_check=gstin_check,
    )


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_bill(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    category: str | None = Form(default=None),
    transaction_state: str | None = Form(default=None),
    transaction_location: str | None = Form(default=None),
    invoice_date_str: str | None = Form(default=None),
    is_specified_premises: bool | None = Form(default=None),
    allow_external_ai: bool = Form(default=False),
    auto_analyze: bool = Form(default=True),
    rotation: int = Form(default=0),
    batch_id: str | None = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_name = _safe_filename(file.filename or "bill")
    ext = Path(raw_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file extension '{ext}'. Allowed: PDF, JPG, JPEG, PNG, WEBP, HEIC.",
        )
    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_size_mb} MB limit.",
        )

    detected_mime = detect_magic_mime(data, raw_name)
    if not detected_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file signature. File bytes do not match a supported PDF or image format.",
        )
    malicious = check_malicious_payload(data, detected_mime)
    if malicious:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=malicious)

    sha256 = compute_sha256(data)
    duplicate_doc = db.scalar(
        select(BillDocument)
        .join(Bill, Bill.id == BillDocument.bill_id)
        .where(
            BillDocument.sha256_hash == sha256,
            Bill.user_id == user.id,
            Bill.deleted_at.is_(None),
        )
    )

    # Optional image rotation preprocessing
    store_bytes = data
    store_mime = detected_mime
    blur_score = None
    is_blurry = False
    prep_meta = None
    if detected_mime.startswith("image/") and detected_mime != "image/heic":
        try:
            enhanced, prep_meta = enhance_image(data, rotation=rotation)
            blur_score = prep_meta["blur_score"]
            is_blurry = prep_meta["is_blurry"]
            if rotation % 360 != 0:
                store_bytes = enhanced
                store_mime = "image/png"
        except Exception:
            pass

    parsed_date = None
    if invoice_date_str:
        try:
            parsed_date = date.fromisoformat(invoice_date_str)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid invoice_date_str (expected YYYY-MM-DD).")

    bill = Bill(
        user_id=user.id,
        title=(title or Path(raw_name).stem or "Uploaded Bill")[:255],
        category=category if category and category != "auto" else "unknown",
        category_user_override=bool(category and category not in {"auto", "unknown"}),
        transaction_state=transaction_state,
        transaction_location=transaction_location,
        invoice_date=parsed_date,
        is_specified_premises=is_specified_premises,
        allow_external_ai=bool(allow_external_ai and user.ai_consent_given),
        duplicate_of_bill_id=duplicate_doc.bill_id if duplicate_doc else None,
        batch_id=batch_id,
        status="uploaded",
    )
    db.add(bill)
    db.flush()

    storage_key = f"users/{user.id}/{bill.id}/{uuid.uuid4().hex}{ext if store_mime != 'image/png' else '.png'}"
    backend_used = storage.put_bytes(storage_key, store_bytes, store_mime)

    doc = BillDocument(
        bill_id=bill.id,
        original_filename=raw_name,
        storage_key=storage_key,
        storage_backend=backend_used,
        content_type=store_mime,
        file_size_bytes=len(store_bytes),
        sha256_hash=sha256,
        blur_score=blur_score,
        is_blurry=is_blurry,
        preprocessing_metadata=prep_meta,
    )
    db.add(doc)
    log_audit_event(db, "bill.uploaded", actor_user_id=user.id, resource_type="bill", resource_id=bill.id)

    job_id = None
    if auto_analyze:
        allowed, used, limit = check_bill_analysis_quota(db, user.id, user.role)
        if allowed:
            job = AnalysisJob(
                bill_id=bill.id,
                user_id=user.id,
                status="queued",
                current_stage="queued",
                stage_index=0,
                total_stages=10,
                progress_percent=0,
                stage_history=[],
            )
            db.add(job)
            db.flush()
            job_id = job.id
            db.commit()
            background_tasks.add_task(run_analysis_job, job.id, bill.allow_external_ai, user.profile.preferred_language if user.profile else "en")
        else:
            db.commit()
            return {
                "bill": _serialize_bill_detail(db, bill, user.id),
                "job_id": None,
                "duplicate_detected": duplicate_doc is not None,
                "warning": f"Monthly analysis quota reached ({used}/{limit}). Upgrade your plan to analyze more bills.",
            }
    else:
        db.commit()

    db.refresh(bill)
    return {
        "bill": _serialize_bill_detail(db, bill, user.id),
        "job_id": job_id,
        "duplicate_detected": duplicate_doc is not None,
    }


@router.get("", response_model=list[BillSummaryOut])
def list_bills(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    batch_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Bill).where(Bill.user_id == user.id, Bill.deleted_at.is_(None))
    if category:
        stmt = stmt.where(Bill.category == category)
    if status_filter:
        stmt = stmt.where(Bill.status == status_filter)
    if batch_id:
        stmt = stmt.where(Bill.batch_id == batch_id)
    if search:
        like = f"%{search}%"
        stmt = stmt.where(
            Bill.title.ilike(like)
            | Bill.merchant_name.ilike(like)
            | Bill.invoice_number.ilike(like)
            | Bill.merchant_gstin.ilike(like)
        )
    bills = list(db.scalars(stmt.order_by(desc(Bill.created_at)).offset(offset).limit(limit)).all())
    out = []
    for b in bills:
        audit = db.scalar(
            select(AuditResult).where(AuditResult.bill_id == b.id).order_by(desc(AuditResult.version))
        )
        out.append(
            BillSummaryOut(
                id=b.id,
                title=b.title,
                category=b.category,
                category_confidence=b.category_confidence,
                category_user_override=b.category_user_override,
                merchant_name=b.merchant_name,
                merchant_gstin=b.merchant_gstin,
                invoice_number=b.invoice_number,
                invoice_date=b.invoice_date,
                transaction_state=b.transaction_state,
                grand_total=b.grand_total,
                amount_paid=b.amount_paid,
                status=b.status,
                approval_status=b.approval_status,
                duplicate_of_bill_id=b.duplicate_of_bill_id,
                created_at=b.created_at,
                updated_at=b.updated_at,
                latest_assessment=audit.compliance_assessment if audit else None,
                confirmed_discrepancy=audit.confirmed_discrepancy if audit else None,
                potential_discrepancy=audit.potential_discrepancy if audit else None,
                evidence_coverage_percent=audit.evidence_coverage_percent if audit else None,
            )
        )
    return out


@router.get("/{bill_id}", response_model=BillDetailOut)
def get_bill(bill_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
    return _serialize_bill_detail(db, bill, user.id)


@router.get("/{bill_id}/documents/{doc_id}/file")
def download_bill_document(
    bill_id: str,
    doc_id: str,
    token: str = Query(...),
    db: Session = Depends(get_db),
):
    claims = verify_document_token(token)
    if not claims or claims["doc_id"] != doc_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired signed document URL.")
    doc = db.scalar(select(BillDocument).where(BillDocument.id == doc_id, BillDocument.bill_id == bill_id))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    bill = db.get(Bill, bill_id)
    if not bill or bill.user_id != claims["uid"] or bill.deleted_at is not None:
        raise HTTPException(status_code=403, detail="Access denied.")
    try:
        content = storage.get_bytes(doc.storage_key, doc.storage_backend)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file not found.")
    return Response(
        content=content,
        media_type=doc.content_type,
        headers={
            "Content-Disposition": f'inline; filename="{_safe_filename(doc.original_filename)}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.patch("/{bill_id}", response_model=BillDetailOut)
def update_bill(
    bill_id: str,
    payload: BillPatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found.")

    data = payload.model_dump(exclude_unset=True, exclude={"items", "field_corrections"})
    if "category" in data and data["category"]:
        bill.category_user_override = True
    if "allow_external_ai" in data and data["allow_external_ai"] and not user.ai_consent_given:
        raise HTTPException(status_code=400, detail="Enable AI data-sharing consent in Settings before allowing external AI analysis.")
    for k, v in data.items():
        setattr(bill, k, v)

    if payload.field_corrections:
        for fname, new_val in payload.field_corrections.items():
            ef = db.scalar(
                select(ExtractedField).where(ExtractedField.bill_id == bill.id, ExtractedField.field_name == fname)
            )
            if ef:
                ef.normalized_value = new_val
                ef.manually_corrected = True
                ef.needs_confirmation = False
            else:
                db.add(
                    ExtractedField(
                        bill_id=bill.id,
                        field_name=fname,
                        original_text=None,
                        normalized_value=new_val,
                        confidence=1,
                        page_number=1,
                        extraction_method="manual",
                        manually_corrected=True,
                        needs_confirmation=False,
                    )
                )

    if payload.items is not None:
        for existing in list(bill.items):
            db.delete(existing)
        db.flush()
        for idx, it in enumerate(payload.items):
            db.add(
                BillItem(
                    bill_id=bill.id,
                    line_order=idx,
                    name=it.name,
                    description=it.description,
                    item_type=it.item_type,
                    quantity=it.quantity,
                    unit=it.unit,
                    unit_price=it.unit_price,
                    mrp=it.mrp,
                    discount_amount=it.discount_amount,
                    taxable_value=it.taxable_value,
                    hsn_code=it.hsn_code,
                    sac_code=it.sac_code,
                    declared_gst_rate=it.declared_gst_rate,
                    cgst_amount=it.cgst_amount,
                    sgst_amount=it.sgst_amount,
                    utgst_amount=it.utgst_amount,
                    igst_amount=it.igst_amount,
                    cess_amount=it.cess_amount,
                    line_total=it.line_total,
                    manually_corrected=True,
                )
            )

    log_audit_event(db, "bill.updated", actor_user_id=user.id, resource_type="bill", resource_id=bill.id)
    db.commit()
    db.refresh(bill)
    return _serialize_bill_detail(db, bill, user.id)


@router.delete("/{bill_id}")
def delete_bill(bill_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found.")
    for doc in bill.documents:
        try:
            storage.delete(doc.storage_key, doc.storage_backend)
        except Exception:
            pass
    bill.deleted_at = utcnow()
    log_audit_event(db, "bill.deleted", actor_user_id=user.id, resource_type="bill", resource_id=bill.id)
    db.commit()
    return {"message": "Bill and stored document removed."}


def _enqueue_analysis(
    bill: Bill,
    user: User,
    req: AnalyzeRequest | None,
    background_tasks: BackgroundTasks,
    db: Session,
) -> AnalysisJobOut:
    allowed, used, limit = check_bill_analysis_quota(db, user.id, user.role)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Monthly bill analysis quota reached ({used}/{limit}).",
        )
    allow_ai = bool((req.allow_external_ai if req else bill.allow_external_ai) and user.ai_consent_given)
    lang = req.language if req else (user.profile.preferred_language if user.profile else "en")
    job = AnalysisJob(
        bill_id=bill.id,
        user_id=user.id,
        status="queued",
        current_stage="queued",
        stage_index=0,
        total_stages=10,
        progress_percent=0,
        stage_history=[],
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(run_analysis_job, job.id, allow_ai, lang)
    return AnalysisJobOut.model_validate(job)


@router.post("/{bill_id}/analyze", response_model=AnalysisJobOut, status_code=status.HTTP_202_ACCEPTED)
def analyze_bill(
    bill_id: str,
    background_tasks: BackgroundTasks,
    payload: AnalyzeRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found.")
    return _enqueue_analysis(bill, user, payload, background_tasks, db)


@router.post("/{bill_id}/reanalyze", response_model=AnalysisJobOut, status_code=status.HTTP_202_ACCEPTED)
def reanalyze_bill(
    bill_id: str,
    background_tasks: BackgroundTasks,
    payload: AnalyzeRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found.")
    return _enqueue_analysis(bill, user, payload, background_tasks, db)


@router.get("/{bill_id}/findings", response_model=list[AuditFindingOut])
def get_bill_findings(bill_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found.")
    audit = db.scalar(
        select(AuditResult).where(AuditResult.bill_id == bill.id).order_by(desc(AuditResult.version))
    )
    if not audit:
        return []
    findings = list(db.scalars(select(AuditFinding).where(AuditFinding.audit_result_id == audit.id)).all())
    return [AuditFindingOut.model_validate(f) for f in findings]


@router.get("/{bill_id}/report")
def download_bill_report(
    bill_id: str,
    fmt: str = Query(default="pdf", pattern="^(pdf|csv|xlsx|json|docx)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bill = get_owned_bill(db, bill_id, user.id)
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found.")
    audit = db.scalar(
        select(AuditResult).where(AuditResult.bill_id == bill.id).order_by(desc(AuditResult.version))
    )
    findings = list(db.scalars(select(AuditFinding).where(AuditFinding.audit_result_id == audit.id)).all()) if audit else []
    payload = build_bill_report_payload(bill, audit, bill.items, findings)

    exporters = {
        "pdf": export_bill_pdf,
        "csv": export_bill_csv,
        "xlsx": export_bill_xlsx,
        "json": export_bill_json,
        "docx": export_bill_docx,
    }
    raw, mime, fname = exporters[fmt](payload)
    return Response(
        content=raw,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{fname}"', "Cache-Control": "private, no-store"},
    )
