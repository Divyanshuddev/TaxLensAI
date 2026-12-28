from collections.abc import Callable

import jwt
from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token, hash_token, utcnow
from app.models.auth import User, UserSession, WorkspaceApiKey

ACCESS_COOKIE_NAME = "taxlens_access"
REFRESH_COOKIE_NAME = "taxlens_refresh"
CSRF_COOKIE_NAME = "taxlens_csrf"


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def get_current_user_optional(
    request: Request,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    access_cookie: str | None = Cookie(default=None, alias=ACCESS_COOKIE_NAME),
) -> User | None:
    token = _extract_bearer(authorization) or access_cookie
    if token:
        try:
            payload = decode_access_token(token)
            user_id = payload.get("sub")
            sid = payload.get("sid")
            if not user_id or not sid:
                return None
            session = db.get(UserSession, sid)
            if not session or session.revoked_at is not None:
                return None
            if session.expires_at.replace(tzinfo=utcnow().tzinfo) < utcnow():
                return None
            user = db.scalar(select(User).where(User.id == user_id, User.deleted_at.is_(None), User.is_active.is_(True)))
            if user:
                request.state.session_id = sid
                request.state.auth_method = "cookie" if (access_cookie and not authorization) else "bearer"
                return user
        except jwt.PyJWTError:
            return None

    # Optional business API key auth (X-API-Key)
    if x_api_key and x_api_key.startswith("tlx_"):
        key_hash = hash_token(x_api_key)
        api_key = db.scalar(
            select(WorkspaceApiKey).where(
                WorkspaceApiKey.key_hash == key_hash,
                WorkspaceApiKey.revoked_at.is_(None),
            )
        )
        if api_key and api_key.created_by:
            user = db.scalar(
                select(User).where(User.id == api_key.created_by, User.deleted_at.is_(None), User.is_active.is_(True))
            )
            if user:
                api_key.last_used_at = utcnow()
                db.commit()
                request.state.auth_method = "api_key"
                return user
    return None


def get_current_user(
    request: Request,
    user: User | None = Depends(get_current_user_optional),
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE_NAME),
) -> User:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    # CSRF check on state-changing requests authenticated via cookies
    if (
        settings.csrf_enabled
        and getattr(request.state, "auth_method", None) == "cookie"
        and request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and csrf_cookie
        and x_csrf_token
        and csrf_cookie != x_csrf_token
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token.")
    return user


def require_roles(*allowed_roles: str) -> Callable:
    def _dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions for this resource.",
            )
        return user

    return _dep
