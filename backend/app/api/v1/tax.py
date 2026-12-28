from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.calculations.engine import calculate_gst_lines, q2
from app.calculations.gstin import validate_gstin_structure
from app.core.database import get_db
from app.core.security import utcnow
from app.integrations.gst_portal import verify_gstin_live
from app.models.audit import GstinVerification
from app.models.auth import User
from app.models.knowledge import GovernmentRule
from app.rules.engine import find_applicable_rules
from app.schemas.tax import (
    GstCalculateRequest,
    GstCalculateResponse,
    GstinRequest,
    GstinResponse,
    TaxVerifyRequest,
)

router = APIRouter(tags=["Tax & GSTIN Verification"])


@router.post("/tax/calculate", response_model=GstCalculateResponse)
def tax_calculate(payload: GstCalculateRequest):
    return calculate_gst_lines(payload)


@router.post("/tax/verify")
def tax_verify(payload: TaxVerifyRequest, db: Session = Depends(get_db)):
    calc = calculate_gst_lines(
        GstCalculateRequest(
            items=payload.items,
            is_inter_state=payload.is_inter_state,
        )
    )
    ctx = {"is_specified_premises": payload.is_specified_premises} if payload.is_specified_premises is not None else {}
    rules = find_applicable_rules(
        db=db,
        category=payload.category,
        invoice_date=payload.invoice_date,
        context=ctx,
    )
    charged_total_tax = q2(
        payload.charged_cgst + payload.charged_sgst + payload.charged_utgst + payload.charged_igst + payload.charged_cess
    )
    diff = q2(charged_total_tax - calc.total_tax)
    return {
        "calculated": calc.model_dump(mode="json"),
        "charged_total_tax": str(charged_total_tax),
        "tax_difference": str(diff),
        "matches_within_tolerance": abs(diff) <= 1,
        "applicable_rules": [r.model_dump(mode="json") for r in rules["matched"]],
        "rule_conflicts": rules["conflicts"],
        "notes": rules["notes"],
    }


@router.get("/tax/rates")
def list_verified_tax_rates(
    category: str | None = Query(default=None),
    effective_on: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    tx_date = effective_on or date.today()
    stmt = select(GovernmentRule).where(
        GovernmentRule.is_active.is_(True),
        GovernmentRule.review_status == "approved",
        GovernmentRule.rule_type.in_(("gst_rate", "exemption")),
        GovernmentRule.effective_start_date <= tx_date,
    ).where(
        (GovernmentRule.effective_end_date.is_(None)) | (GovernmentRule.effective_end_date >= tx_date)
    )
    if category:
        stmt = stmt.where(GovernmentRule.category == category)
    rows = list(db.scalars(stmt.order_by(GovernmentRule.category, GovernmentRule.tax_rate_percent)).all())
    return [
        {
            "id": r.id,
            "code": r.code,
            "title": r.title,
            "category": r.category,
            "tax_rate_percent": float(r.tax_rate_percent) if r.tax_rate_percent is not None else None,
            "cess_rate_percent": float(r.cess_rate_percent) if r.cess_rate_percent is not None else 0.0,
            "hsn_sac_prefixes": r.hsn_sac_prefixes or [],
            "notification_number": r.notification_number,
            "official_url": r.official_url,
            "effective_start_date": r.effective_start_date.isoformat(),
            "conditions_text": r.conditions_text,
            "source_type": "government_rule",
        }
        for r in rows
    ]


@router.post("/gstin/validate", response_model=GstinResponse)
def gstin_validate(payload: GstinRequest):
    return validate_gstin_structure(payload.gstin)


@router.post("/gstin/verify", response_model=GstinResponse)
async def gstin_verify(
    payload: GstinRequest,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    res = validate_gstin_structure(payload.gstin)
    if res.format_valid and res.checksum_valid:
        live = await verify_gstin_live(res.gstin)
        res.provider_used = live.get("provider")
        if live.get("available"):
            res.verification_status = "registration_verified"
            res.status_label = "Officially Verified via Authorized GSP"
            res.legal_name_from_registry = live.get("legal_name")
            res.registration_status_from_registry = live.get("registration_status")
            if payload.merchant_name and res.legal_name_from_registry:
                res.merchant_name_match = (
                    payload.merchant_name.lower().strip() in res.legal_name_from_registry.lower()
                    or res.legal_name_from_registry.lower() in payload.merchant_name.lower()
                )
            res.explanation = "GSTIN verified through the configured authorized GSP integration."
        else:
            res.verification_status = "registration_unavailable"
            res.status_label = "Checksum Valid — Live Registry Unavailable"
            res.explanation = (
                "Structure and Mod-36 checksum are valid. " + str(live.get("message", ""))
            )

    db.add(
        GstinVerification(
            user_id=user.id if user else None,
            bill_id=payload.bill_id,
            gstin=res.gstin,
            format_valid=res.format_valid,
            checksum_valid=res.checksum_valid,
            state_code=res.state_code,
            state_name=res.state_name,
            pan_extracted=res.pan_extracted,
            pan_valid=res.pan_valid,
            entity_type_hint=res.entity_type_hint,
            verification_status=res.verification_status,
            legal_name_from_registry=res.legal_name_from_registry,
            registration_status_from_registry=res.registration_status_from_registry,
            merchant_name_match=res.merchant_name_match,
            provider_used=res.provider_used,
            checked_at=utcnow(),
        )
    )
    db.commit()
    return res
