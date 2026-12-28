from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.audit import AuditFinding, AuditResult
from app.models.auth import User
from app.models.bills import Bill
from app.models.consumer import Complaint, ComplaintEvent
from app.reports.generator import build_bill_report_payload, export_complaint_document
from app.schemas.consumer import ComplaintGenerateRequest, ComplaintOut, ComplaintPatchRequest
from app.services.complaint_service import generate_complaint_draft

router = APIRouter(prefix="/complaints", tags=["Consumer Complaints"])


@router.post("/generate", response_model=ComplaintOut, status_code=status.HTTP_201_CREATED)
def generate_complaint(
    payload: ComplaintGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = generate_complaint_draft(db, user.id, payload)
    return ComplaintOut.model_validate(complaint)


@router.get("", response_model=list[ComplaintOut])
def list_complaints(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Complaint).where(Complaint.user_id == user.id).order_by(desc(Complaint.updated_at))).all())
    return [ComplaintOut.model_validate(r) for r in rows]


@router.patch("/{complaint_id}", response_model=ComplaintOut)
def update_complaint(
    complaint_id: str,
    payload: ComplaintPatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comp = db.scalar(select(Complaint).where(Complaint.id == complaint_id, Complaint.user_id == user.id))
    if not comp:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    if payload.subject is not None:
        comp.subject = payload.subject
    if payload.body_text is not None:
        comp.body_text = payload.body_text
    if payload.reference_number is not None:
        comp.reference_number = payload.reference_number
    if payload.status is not None and payload.status != comp.status:
        comp.status = payload.status
        db.add(
            ComplaintEvent(
                complaint_id=comp.id,
                event_type="status_change",
                status=payload.status,
                note=payload.event_note or f"Status updated manually to {payload.status}.",
            )
        )
    elif payload.event_note:
        db.add(ComplaintEvent(complaint_id=comp.id, event_type="note", status=comp.status, note=payload.event_note))
    db.commit()
    db.refresh(comp)
    return ComplaintOut.model_validate(comp)


@router.get("/{complaint_id}/export")
def export_complaint(
    complaint_id: str,
    fmt: str = Query(default="pdf", pattern="^(pdf|docx|bundle)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comp = db.scalar(select(Complaint).where(Complaint.id == complaint_id, Complaint.user_id == user.id))
    if not comp:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    rep_payload = None
    if fmt == "bundle" and comp.bill_id:
        bill = db.scalar(select(Bill).where(Bill.id == comp.bill_id, Bill.user_id == user.id))
        if bill:
            audit = db.scalar(select(AuditResult).where(AuditResult.bill_id == bill.id).order_by(desc(AuditResult.version)))
            findings = list(db.scalars(select(AuditFinding).where(AuditFinding.audit_result_id == audit.id)).all()) if audit else []
            rep_payload = build_bill_report_payload(bill, audit, bill.items, findings)
    raw, mime, fname = export_complaint_document(comp, fmt=fmt, report_payload=rep_payload)
    return Response(
        content=raw,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{fname}"', "Cache-Control": "private, no-store"},
    )
