from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.calculations.comparator import compare_bill_records
from app.core.database import get_db
from app.models.auth import User
from app.models.bills import Bill
from app.schemas.consumer import CompareBillsRequest

router = APIRouter(prefix="/compare", tags=["Bill Comparison"])


@router.post("")
def compare_bills(
    payload: CompareBillsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bills = list(
        db.scalars(
            select(Bill).where(
                Bill.id.in_(payload.bill_ids),
                Bill.user_id == user.id,
                Bill.deleted_at.is_(None),
            )
        ).all()
    )
    if len(bills) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 valid bills owned by your account to compare.")

    records = [
        {
            "id": b.id,
            "title": b.title,
            "merchant_name": b.merchant_name,
            "category": b.category,
            "invoice_date": b.invoice_date,
            "billing_period_start": b.billing_period_start,
            "billing_period_end": b.billing_period_end,
            "transaction_state": b.transaction_state,
            "subtotal": b.subtotal,
            "taxable_value": b.taxable_value,
            "cgst_total": b.cgst_total,
            "sgst_total": b.sgst_total,
            "utgst_total": b.utgst_total,
            "igst_total": b.igst_total,
            "cess_total": b.cess_total,
            "service_charge": b.service_charge,
            "convenience_fee": b.convenience_fee,
            "delivery_charge": b.delivery_charge,
            "packaging_charge": b.packaging_charge,
            "government_duties": b.government_duties,
            "additional_charges": b.additional_charges,
            "grand_total": b.grand_total,
            "items": [
                {
                    "name": it.name,
                    "quantity": it.quantity,
                    "unit_price": it.unit_price,
                    "line_total": it.line_total,
                    "declared_gst_rate": it.declared_gst_rate,
                }
                for it in b.items
            ],
        }
        for b in bills
    ]
    return compare_bill_records(records)
