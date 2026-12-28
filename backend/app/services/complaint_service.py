from decimal import Decimal

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.calculations.engine import ZERO, q2, to_decimal
from app.models.audit import AuditResult
from app.models.bills import Bill
from app.models.consumer import Complaint, ComplaintEvent
from app.schemas.consumer import ComplaintGenerateRequest

PORTAL_MAP = {
    "merchant": None,
    "nch": "https://consumerhelpline.gov.in/",
    "consumer_commission": "https://edaakhil.nic.in/",
    "gst_grievance": "https://selfservice.gstsystem.in/",
    "electricity_provider": "https://consumerhelpline.gov.in/",
    "telecom_provider": "https://consumerhelpline.gov.in/",
    "ecommerce_marketplace": "https://consumerhelpline.gov.in/",
    "state_department": "https://consumeraffairs.nic.in/",
}


def generate_complaint_draft(db: Session, user_id: str, req: ComplaintGenerateRequest) -> Complaint:
    bill: Bill | None = None
    audit: AuditResult | None = None
    if req.bill_id:
        bill = db.scalar(select(Bill).where(Bill.id == req.bill_id, Bill.user_id == user_id, Bill.deleted_at.is_(None)))
        if bill:
            audit = db.scalar(
                select(AuditResult)
                .where(AuditResult.bill_id == bill.id)
                .order_by(desc(AuditResult.version))
            )

    merchant_name = req.merchant_name or (bill.merchant_name if bill else None) or "the Merchant"
    inv_no = req.invoice_number or (bill.invoice_number if bill else None) or "N/A"
    inv_date = str(bill.invoice_date) if (bill and bill.invoice_date) else "N/A"
    gstin = bill.merchant_gstin if bill else "N/A"
    total_amt = bill.grand_total if bill else None

    disputed = req.custom_disputed_amount
    if disputed is None and audit:
        disputed = q2(to_decimal(audit.confirmed_discrepancy, ZERO) + to_decimal(audit.potential_discrepancy, ZERO))
    if disputed is None:
        disputed = ZERO

    references: list[dict] = []
    issue_lines: list[str] = []
    if audit:
        for f in audit.findings:
            if f.status in {"confirmed_calculation_error", "potential_regulatory_violation"}:
                issue_lines.append(
                    f"- {f.title} (Status: {f.status}, Actual: ₹{f.actual_amount or '—'}, Expected: ₹{f.expected_amount or '—'}): {f.explanation_en}"
                )
                for ev in f.evidence:
                    references.append(
                        {
                            "title": ev.source_title,
                            "notification_number": ev.notification_number,
                            "official_url": ev.official_url,
                        }
                    )

    if not issue_lines:
        issue_lines.append("- Billing discrepancy identified for verification and clarification (see attached invoice).")

    subject = req.custom_subject or (
        f"Request for Billing Review & Refund of Disputed Amount (₹{disputed}) — Invoice {inv_no}"
    )
    consumer_name = req.consumer_name or "[Your Full Name]"
    consumer_contact = " | ".join(x for x in [req.consumer_email, req.consumer_phone] if x) or "[Email / Phone]"

    ref_text = "\n".join(
        f"- {r['title']} ({r.get('notification_number') or ''}) — {r.get('official_url') or ''}"
        for r in references
    ) or "- Retain original invoice and applicable statutory notification before submission."

    body = (
        f"To,\n"
        f"The Grievance Redressal Officer / Customer Support,\n"
        f"{merchant_name}\n\n"
        f"Subject: {subject}\n\n"
        f"Respected Sir/Madam,\n\n"
        f"I am writing to raise a billing discrepancy regarding the following transaction:\n"
        f"- Merchant: {merchant_name}\n"
        f"- GSTIN (as printed): {gstin}\n"
        f"- Invoice / Receipt Number: {inv_no}\n"
        f"- Invoice Date: {inv_date}\n"
        f"- Total Amount Billed: ₹{total_amt if total_amt is not None else 'N/A'}\n"
        f"- Disputed Amount Under Review: ₹{disputed}\n\n"
        f"Summary of Identified Issues:\n"
        + "\n".join(issue_lines)
        + "\n\n"
        + (f"Additional Consumer Notes:\n{req.additional_notes}\n\n" if req.additional_notes else "")
        + f"Referenced Public Guidelines / Notifications:\n{ref_text}\n\n"
        f"Requested Resolution:\n"
        f"Please review this invoice, share the itemized tax calculation basis, and either issue a corrected tax invoice "
        f"or refund any confirmed excess charge of ₹{disputed} within 7–15 working days.\n\n"
        f"Note: This draft is prepared for manual review and submission. It does not guarantee a refund or constitute formal legal advice.\n\n"
        f"Sincerely,\n{consumer_name}\n{consumer_contact}\n{req.consumer_address or ''}"
    )

    checklist = [
        "Copy of the original invoice / receipt (digital PDF or clear photo)",
        "Payment confirmation screenshot / bank / UPI / card statement",
        "TaxLens AI downloadable PDF audit report",
        "Photo of menu / checkout price / product MRP label (if applicable)",
        "Prior correspondence with merchant customer support (if any)",
    ]

    complaint = Complaint(
        user_id=user_id,
        bill_id=bill.id if bill else None,
        destination=req.destination,
        official_portal_url=PORTAL_MAP.get(req.destination),
        subject=subject[:300],
        body_text=body,
        consumer_details={
            "name": req.consumer_name,
            "email": req.consumer_email,
            "phone": req.consumer_phone,
            "address": req.consumer_address,
        },
        merchant_details={
            "name": merchant_name,
            "gstin": gstin,
            "invoice_number": inv_no,
            "invoice_date": inv_date,
        },
        disputed_amount=Decimal(str(disputed)),
        references_json=references,
        checklist_json=checklist,
        status="draft",
    )
    db.add(complaint)
    db.flush()
    db.add(
        ComplaintEvent(
            complaint_id=complaint.id,
            event_type="created",
            status="draft",
            note="Draft generated from bill audit findings. Never auto-submitted.",
        )
    )
    db.commit()
    db.refresh(complaint)
    return complaint
