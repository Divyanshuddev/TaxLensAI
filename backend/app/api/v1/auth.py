from datetime import timedelta

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    get_current_user,
)
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import rate_limiter
from app.core.security import generate_opaque_token, hash_password, hash_token, utcnow
from app.models.auth import User, UserSession, VerificationToken
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    GenericMessage,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
    VerifyEmailRequest,
)
from app.services.auth_service import (
    authenticate_user,
    create_session_tokens,
    export_user_personal_data,
    log_audit_event,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _cookie_security() -> tuple[bool, str]:
    samesite = settings.cookie_samesite
    # Browsers reject SameSite=None unless Secure=True
    secure = settings.cookie_secure or samesite == "none" or settings.app_env == "production"
    return secure, samesite


def _set_auth_cookies(response: Response, access: str, refresh: str, csrf: str) -> None:
    secure, samesite = _cookie_security()
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=settings.access_token_minutes * 60,
        domain=settings.cookie_domain,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=settings.refresh_token_days * 86400,
        domain=settings.cookie_domain,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf,
        httponly=False,
        secure=secure,
        samesite=samesite,
        max_age=settings.refresh_token_days * 86400,
        domain=settings.cookie_domain,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    secure, samesite = _cookie_security()
    for name, path in ((ACCESS_COOKIE_NAME, "/"), (REFRESH_COOKIE_NAME, "/api/v1/auth"), (CSRF_COOKIE_NAME, "/")):
        response.delete_cookie(
            key=name,
            path=path,
            domain=settings.cookie_domain,
            secure=secure,
            samesite=samesite,
        )


def _rate_check(request: Request, action: str) -> None:
    if not settings.rate_limit_enabled:
        return
    ip = request.client.host if request.client else "unknown"
    ok, retry = rate_limiter.check(f"{action}:{ip}", settings.auth_rate_limit_per_minute, 60)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many requests. Retry in {retry}s.",
            headers={"Retry-After": str(retry)},
        )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    _rate_check(request, "register")
    ip = request.client.host if request.client else None
    try:
        user, verify_raw = register_user(
            db=db,
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
            state=payload.state,
            preferred_language=payload.preferred_language,
            ai_consent_given=payload.ai_consent_given,
            ip_address=ip,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    access, refresh, csrf, _ = create_session_tokens(
        db, user, user_agent=request.headers.get("user-agent"), ip_address=ip
    )
    _set_auth_cookies(response, access, refresh, csrf)
    preview = verify_raw if (settings.app_env in {"development", "test"} and not settings.smtp_host) else None
    return AuthResponse(
        user=UserOut.model_validate(user),
        csrf_token=csrf,
        access_token_expires_in=settings.access_token_minutes * 60,
        verification_token_preview=preview,
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    _rate_check(request, "login")
    ip = request.client.host if request.client else None
    user = authenticate_user(db, payload.email, payload.password)
    if not user:
        log_audit_event(db, "auth.login_failed", ip_address=ip, outcome="denied", metadata={"email_domain": payload.email.split("@")[-1]})
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    access, refresh, csrf, _ = create_session_tokens(
        db, user, user_agent=request.headers.get("user-agent"), ip_address=ip
    )
    log_audit_event(db, "auth.login", actor_user_id=user.id, ip_address=ip)
    db.commit()
    _set_auth_cookies(response, access, refresh, csrf)
    return AuthResponse(
        user=UserOut.model_validate(user),
        csrf_token=csrf,
        access_token_expires_in=settings.access_token_minutes * 60,
    )


@router.post("/logout", response_model=GenericMessage)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    refresh_cookie: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
):
    if refresh_cookie:
        sess = db.scalar(select(UserSession).where(UserSession.refresh_token_hash == hash_token(refresh_cookie)))
        if sess:
            sess.revoked_at = utcnow()
            log_audit_event(db, "auth.logout", actor_user_id=sess.user_id, ip_address=request.client.host if request.client else None)
            db.commit()
    _clear_auth_cookies(response)
    return GenericMessage(message="Signed out successfully.")


@router.post("/refresh", response_model=AuthResponse)
def refresh_tokens(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    refresh_cookie: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
):
    if not refresh_cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh session present.")
    sess = db.scalar(
        select(UserSession).where(
            UserSession.refresh_token_hash == hash_token(refresh_cookie),
            UserSession.revoked_at.is_(None),
        )
    )
    if not sess or sess.expires_at.replace(tzinfo=utcnow().tzinfo) < utcnow():
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or revoked.")
    user = db.scalar(select(User).where(User.id == sess.user_id, User.deleted_at.is_(None), User.is_active.is_(True)))
    if not user:
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive.")

    # Rotate refresh token
    sess.revoked_at = utcnow()
    access, refresh, csrf, _ = create_session_tokens(
        db, user, user_agent=request.headers.get("user-agent"), ip_address=request.client.host if request.client else None
    )
    _set_auth_cookies(response, access, refresh, csrf)
    return AuthResponse(
        user=UserOut.model_validate(user),
        csrf_token=csrf,
        access_token_expires_in=settings.access_token_minutes * 60,
    )


@router.post("/forgot-password", response_model=GenericMessage)
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    _rate_check(request, "forgot")
    user = db.scalar(select(User).where(User.email == payload.email.lower().strip(), User.deleted_at.is_(None)))
    preview = None
    if user:
        raw = generate_opaque_token(24)
        db.add(
            VerificationToken(
                user_id=user.id,
                purpose="password_reset",
                token_hash=hash_token(raw),
                expires_at=utcnow() + timedelta(hours=1),
            )
        )
        log_audit_event(db, "auth.password_reset_requested", actor_user_id=user.id)
        db.commit()
        if settings.app_env in {"development", "test"} and not settings.smtp_host:
            preview = raw
    return GenericMessage(
        message="If an account matches that email, password reset instructions have been issued.",
        detail="SMTP not configured in this environment; development preview token returned." if preview else None,
        reset_token_preview=preview,
    )


@router.post("/reset-password", response_model=GenericMessage)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    vt = db.scalar(
        select(VerificationToken).where(
            VerificationToken.token_hash == hash_token(payload.token),
            VerificationToken.purpose == "password_reset",
            VerificationToken.consumed_at.is_(None),
        )
    )
    if not vt or vt.expires_at.replace(tzinfo=utcnow().tzinfo) < utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    user = db.get(User, vt.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")
    user.password_hash = hash_password(payload.new_password)
    vt.consumed_at = utcnow()
    # Revoke active sessions
    for sess in db.scalars(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))).all():
        sess.revoked_at = utcnow()
    log_audit_event(db, "auth.password_reset_completed", actor_user_id=user.id)
    db.commit()
    return GenericMessage(message="Password updated. Please sign in with your new password.")


@router.post("/verify-email", response_model=GenericMessage)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    vt = db.scalar(
        select(VerificationToken).where(
            VerificationToken.token_hash == hash_token(payload.token),
            VerificationToken.purpose == "email_verify",
            VerificationToken.consumed_at.is_(None),
        )
    )
    if not vt or vt.expires_at.replace(tzinfo=utcnow().tzinfo) < utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired verification token.")
    user = db.get(User, vt.user_id)
    if user:
        user.email_verified = True
        vt.consumed_at = utcnow()
        log_audit_event(db, "auth.email_verified", actor_user_id=user.id)
        db.commit()
    return GenericMessage(message="Email address verified.")


@router.get("/google/status")
def google_oauth_status():
    configured = bool(settings.google_client_id and settings.google_client_secret and settings.google_redirect_uri)
    return {
        "configured": configured,
        "message": (
            "Google OAuth is ready."
            if configured
            else "Google OAuth requires GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI."
        ),
    }


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut)
def update_me(payload: ProfileUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.ai_consent_given is not None:
        user.ai_consent_given = payload.ai_consent_given
        if payload.ai_consent_given:
            user.ai_consent_at = utcnow()
    if user.profile:
        for field in ("phone", "state", "city", "address", "preferred_language", "theme", "gstin", "organization_name", "data_retention_days"):
            val = getattr(payload, field)
            if val is not None:
                setattr(user.profile, field, val)
    log_audit_event(db, "user.profile_updated", actor_user_id=user.id)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/me/export")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = export_user_personal_data(db, user)
    log_audit_event(db, "user.data_exported", actor_user_id=user.id)
    db.commit()
    return Response(
        content=data,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="taxlens-personal-data-export.json"'},
    )


@router.delete("/me", response_model=GenericMessage)
def delete_my_account(response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.is_active = False
    user.deleted_at = utcnow()
    user.email = f"deleted-{user.id}@deleted.invalid"
    for sess in db.scalars(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))).all():
        sess.revoked_at = utcnow()
    log_audit_event(db, "user.account_deleted", actor_user_id=user.id)
    db.commit()
    _clear_auth_cookies(response)
    return GenericMessage(message="Account deactivated and scheduled for permanent deletion.")
