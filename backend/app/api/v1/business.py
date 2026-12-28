import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import hash_token, utcnow
from app.models.auth import User, Workspace, WorkspaceApiKey, WorkspaceMember
from app.models.bills import Bill, Merchant
from app.schemas.platform import ApiKeyCreateRequest, WorkspaceCreateRequest

router = APIRouter(prefix="/business", tags=["Business Workspace"])


@router.get("/workspaces")
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    memberships = list(db.scalars(select(WorkspaceMember).where(WorkspaceMember.user_id == user.id)).all())
    ws_ids = [m.workspace_id for m in memberships]
    if not ws_ids:
        return []
    workspaces = list(db.scalars(select(Workspace).where(Workspace.id.in_(ws_ids))).all())
    role_map = {m.workspace_id: m.role for m in memberships}
    return [
        {
            "id": w.id,
            "name": w.name,
            "slug": w.slug,
            "workspace_type": w.workspace_type,
            "gstin": w.gstin,
            "state": w.state,
            "role": role_map.get(w.id, "member"),
        }
        for w in workspaces
    ]


@router.post("/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slug = f"{payload.name.lower().replace(' ', '-')[:40]}-{secrets.token_hex(3)}"
    ws = Workspace(
        name=payload.name.strip(),
        slug=slug,
        workspace_type="business",
        owner_id=user.id,
        gstin=payload.gstin,
        state=payload.state,
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.commit()
    return {"id": ws.id, "name": ws.name, "slug": ws.slug, "workspace_type": ws.workspace_type}


@router.get("/vendors")
def list_vendors(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(
            Bill.merchant_name,
            Bill.merchant_gstin,
            func.count(Bill.id).label("bill_count"),
            func.coalesce(func.sum(Bill.grand_total), 0).label("total_spend"),
        )
        .where(Bill.user_id == user.id, Bill.deleted_at.is_(None), Bill.merchant_name.is_not(None))
        .group_by(Bill.merchant_name, Bill.merchant_gstin)
        .order_by(desc("total_spend"))
    ).all()
    custom_merchants = list(db.scalars(select(Merchant).where(Merchant.owner_id == user.id)).all())
    return {
        "vendors": [
            {
                "merchant_name": r[0],
                "merchant_gstin": r[1],
                "bill_count": int(r[2]),
                "total_spend": float(r[3]),
            }
            for r in rows
        ],
        "saved_merchants": [
            {"id": m.id, "name": m.name, "gstin": m.gstin, "category": m.category, "state": m.state}
            for m in custom_merchants
        ],
    }


@router.get("/api-keys")
def list_api_keys(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = list(
        db.scalars(
            select(WorkspaceMember.workspace_id).where(
                WorkspaceMember.user_id == user.id,
                WorkspaceMember.role.in_(("owner", "admin")),
            )
        ).all()
    )
    if not ws_ids:
        return []
    keys = list(
        db.scalars(
            select(WorkspaceApiKey)
            .where(WorkspaceApiKey.workspace_id.in_(ws_ids), WorkspaceApiKey.revoked_at.is_(None))
            .order_by(desc(WorkspaceApiKey.created_at))
        ).all()
    )
    return [
        {
            "id": k.id,
            "workspace_id": k.workspace_id,
            "name": k.name,
            "key_prefix": k.key_prefix,
            "last_used_at": k.last_used_at,
            "created_at": k.created_at,
        }
        for k in keys
    ]


@router.post("/api-keys", status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: ApiKeyCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == payload.workspace_id,
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.role.in_(("owner", "admin")),
        )
    )
    if not member:
        raise HTTPException(status_code=403, detail="Only workspace owners or admins can create API keys.")
    raw_key = f"tlx_{secrets.token_urlsafe(28)}"
    rec = WorkspaceApiKey(
        workspace_id=payload.workspace_id,
        created_by=user.id,
        name=payload.name,
        key_prefix=raw_key[:12],
        key_hash=hash_token(raw_key),
    )
    db.add(rec)
    db.commit()
    return {
        "id": rec.id,
        "name": rec.name,
        "key_prefix": rec.key_prefix,
        "api_key": raw_key,
        "warning": "Store this API key securely now. It will not be displayed again.",
    }


@router.delete("/api-keys/{key_id}")
def revoke_api_key(key_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = db.get(WorkspaceApiKey, key_id)
    if not rec:
        raise HTTPException(status_code=404, detail="API key not found.")
    member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == rec.workspace_id,
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.role.in_(("owner", "admin")),
        )
    )
    if not member:
        raise HTTPException(status_code=403, detail="Permission denied.")
    rec.revoked_at = utcnow()
    db.commit()
    return {"message": "API key revoked."}


@router.get("/duplicates")
def list_duplicate_bills(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bills = list(
        db.scalars(
            select(Bill).where(
                Bill.user_id == user.id,
                Bill.deleted_at.is_(None),
                Bill.duplicate_of_bill_id.is_not(None),
            )
        ).all()
    )
    return [
        {
            "id": b.id,
            "title": b.title,
            "merchant_name": b.merchant_name,
            "grand_total": float(b.grand_total) if b.grand_total is not None else None,
            "duplicate_of_bill_id": b.duplicate_of_bill_id,
            "created_at": b.created_at,
        }
        for b in bills
    ]
