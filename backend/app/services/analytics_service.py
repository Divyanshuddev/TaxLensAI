from decimal import Decimal
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.calculations.engine import ZERO, q2, to_decimal
from app.models.audit import AuditFinding, AuditResult
from app.models.bills import Bill
from app.models.consumer import Complaint


def build_analytics_summary(
    db: Session,
    user_id: str,
    category: str | None = None,
    merchant: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    stmt = select(Bill).where(Bill.user_id == user_id, Bill.deleted_at.is_(None))
    if category:
        stmt = stmt.where(Bill.category == category)
    if merchant:
        stmt = stmt.where(Bill.merchant_name.ilike(f"%{merchant}%"))
    if date_from:
        stmt = stmt.where(Bill.invoice_date >= date_from)
    if date_to:
        stmt = stmt.where(Bill.invoice_date <= date_to)
    if status:
        stmt = stmt.where(Bill.status == status)

    bills = list(db.scalars(stmt.order_by(desc(Bill.invoice_date))).all())
    bill_ids = [b.id for b in bills]

    total_spending = ZERO
    total_tax_paid = ZERO
    category_totals: dict[str, Decimal] = {}
    merchant_totals: dict[str, Decimal] = {}
    monthly_totals: dict[str, dict[str, Any]] = {}

    for b in bills:
        amt = q2(to_decimal(b.grand_total, ZERO))
        tax = q2(
            to_decimal(b.cgst_total, ZERO)
            + to_decimal(b.sgst_total, ZERO)
            + to_decimal(b.utgst_total, ZERO)
            + to_decimal(b.igst_total, ZERO)
            + to_decimal(b.cess_total, ZERO)
        )
        total_spending += amt
        total_tax_paid += tax
        category_totals[b.category] = q2(category_totals.get(b.category, ZERO) + amt)
        mname = b.merchant_name or "Unknown Merchant"
        merchant_totals[mname] = q2(merchant_totals.get(mname, ZERO) + amt)
        mkey = b.invoice_date.strftime("%Y-%m") if b.invoice_date else b.created_at.strftime("%Y-%m")
        bucket = monthly_totals.setdefault(mkey, {"month": mkey, "spending": ZERO, "actual_tax": ZERO, "expected_tax": ZERO, "discrepancy": ZERO, "count": 0})
        bucket["spending"] += amt
        bucket["actual_tax"] += tax
        bucket["count"] += 1

    confirmed_disc = ZERO
    potential_disc = ZERO
    expected_tax_sum = ZERO
    issue_counts: dict[str, int] = {}

    if bill_ids:
        audits = list(
            db.scalars(
                select(AuditResult)
                .where(AuditResult.bill_id.in_(bill_ids))
                .order_by(desc(AuditResult.version))
            ).all()
        )
        latest_by_bill: dict[str, AuditResult] = {}
        for a in audits:
            if a.bill_id not in latest_by_bill:
                latest_by_bill[a.bill_id] = a

        bill_map = {b.id: b for b in bills}
        for bid, a in latest_by_bill.items():
            confirmed_disc += q2(to_decimal(a.confirmed_discrepancy, ZERO))
            potential_disc += q2(to_decimal(a.potential_discrepancy, ZERO))
            if a.expected_tax_total is not None:
                expected_tax_sum += q2(to_decimal(a.expected_tax_total, ZERO))
            b = bill_map[bid]
            mkey = b.invoice_date.strftime("%Y-%m") if b.invoice_date else b.created_at.strftime("%Y-%m")
            if mkey in monthly_totals:
                monthly_totals[mkey]["discrepancy"] += q2(to_decimal(a.confirmed_discrepancy, ZERO) + to_decimal(a.potential_discrepancy, ZERO))
                if a.expected_tax_total is not None:
                    monthly_totals[mkey]["expected_tax"] += q2(to_decimal(a.expected_tax_total, ZERO))

        findings = list(
            db.scalars(
                select(AuditFinding).where(
                    AuditFinding.audit_result_id.in_([a.id for a in latest_by_bill.values()]),
                    AuditFinding.status != "verified_correct",
                )
            ).all()
        )
        for f in findings:
            issue_counts[f.finding_type] = issue_counts.get(f.finding_type, 0) + 1

    complaints_count = len(list(db.scalars(select(Complaint.id).where(Complaint.user_id == user_id)).all()))

    return {
        "total_bills": len(bills),
        "total_spending": float(total_spending),
        "total_tax_paid": float(total_tax_paid),
        "expected_tax_total": float(expected_tax_sum),
        "confirmed_discrepancies": float(confirmed_disc),
        "potential_overpayments": float(potential_disc),
        "complaints_count": complaints_count,
        "by_category": [
            {"category": k, "amount": float(v)}
            for k, v in sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
        ],
        "by_merchant": [
            {"merchant": k, "amount": float(v)}
            for k, v in sorted(merchant_totals.items(), key=lambda x: x[1], reverse=True)[:10]
        ],
        "monthly_trends": [
            {
                "month": m["month"],
                "spending": float(q2(m["spending"])),
                "actual_tax": float(q2(m["actual_tax"])),
                "expected_tax": float(q2(m["expected_tax"])),
                "discrepancy": float(q2(m["discrepancy"])),
                "count": m["count"],
            }
            for m in sorted(monthly_totals.values(), key=lambda x: x["month"])
        ],
        "frequent_issues": [
            {"issue_type": k, "count": v}
            for k, v in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)
        ],
    }
