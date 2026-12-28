from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.bills import Bill


def get_owned_bill(db: Session, bill_id: str, user_id: str, include_deleted: bool = False) -> Bill | None:
    stmt = select(Bill).where(Bill.id == bill_id, Bill.user_id == user_id)
    if not include_deleted:
        stmt = stmt.where(Bill.deleted_at.is_(None))
    return db.scalar(stmt)
