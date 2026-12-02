"""Authentication, registration, demo role switcher, profile, and password reset endpoints."""

from datetime import datetime, timedelta, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, joinedload

from app.api.v1.serializers import serialize_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import (
    ROLE_FACULTY,
    ROLE_MSME_PARTNER,
    ROLE_NGO_PARTNER,
    ROLE_STUDENT,
    bearer_scheme,
    get_client_ip,
    get_current_user,
)
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    rate_limit_auth,
    verify_password,
)
from app.models.system import SystemSetting
from app.models.users import (
    Department,
    FacultyProfile,
    PartnerProfile,
    PasswordResetToken,
    Role,
    StudentProfile,
    User,
    UserSession,
)
from app.schemas.schemas import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    UserLoginRequest,
    UserRegisterRequest,
)
from app.services.audit import record_audit_log
from app.services.notifications import notify_user, render_seeds_email_html, send_email_or_outbox

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _is_institutional_email_required(db: Session) -> bool:
    setting = db.query(SystemSetting).filter(SystemSetting.key == "require_institutional_email").first()
    if setting:
        return setting.value.lower() == "true"
    return settings.REQUIRE_INSTITUTIONAL_EMAIL


@router.get("/meta", summary="Public registration metadata (departments, roles, institutional email policy)")
def get_auth_meta(db: Session = Depends(get_db)):
    departments = db.query(Department).filter(Department.is_active == True).order_by(Department.code).all()
    roles = db.query(Role).order_by(Role.id).all()
    return {
        "university_name": settings.UNIVERSITY_NAME,
        "require_institutional_email": _is_institutional_email_required(db),
        "institutional_domains": settings.institutional_domains_list,
        "departments": [
            {"id": d.id, "code": d.code, "name": d.name, "building": d.building}
            for d in departments
        ],
        "registerable_roles": [
            {"name": r.name, "display_name": r.display_name}
            for r in roles
            if r.name in {ROLE_STUDENT, ROLE_FACULTY, ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}
        ],
    }


@router.get("/demo-accounts", summary="List pre-seeded demo accounts for college presentation role switcher")
def list_demo_accounts(db: Session = Depends(get_db)):
    users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.is_demo_account == True, User.is_active == True)
        .order_by(User.id)
        .all()
    )
    return {
        "accounts": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role_name": u.role.name if u.role else "",
                "role_display": u.role.display_name if u.role else "",
                "department_code": u.department.code if u.department else None,
            }
            for u in users
        ]
    }


@router.post("/demo-switch/{user_id}", response_model=AuthTokenResponse, summary="Quick login as pre-seeded demo account")
def demo_switch(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
            joinedload(User.student_profile),
            joinedload(User.faculty_profile),
            joinedload(User.partner_profile),
        )
        .filter(User.id == user_id, User.is_demo_account == True, User.is_active == True)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="Demo account not found.")

    token, jti, expires_at = create_access_token(str(user.id), user.role.name)
    db.add(UserSession(user_id=user.id, jti=jti, expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(db, "DEMO_ROLE_SWITCH", "User", user.id, f"Switched to demo role {user.role.name}", actor=user, ip_address=get_client_ip(request))
    db.commit()
    db.refresh(user)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit_auth)])
def register(payload: UserRegisterRequest, request: Request, db: Session = Depends(get_db)):
    email_lower = payload.email.lower().strip()
    if db.query(User).filter(User.email == email_lower).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    allowed_self_register = {ROLE_STUDENT, ROLE_FACULTY, ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}
    role_name = payload.role_name.upper().strip()
    if role_name not in allowed_self_register:
        raise HTTPException(
            status_code=400,
            detail="Self-registration is allowed only for STUDENT, FACULTY, MSME_PARTNER, or NGO_PARTNER.",
        )

    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role specified.")

    if role_name == ROLE_STUDENT and _is_institutional_email_required(db):
        domain = email_lower.split("@")[-1]
        if domain not in settings.institutional_domains_list:
            raise HTTPException(
                status_code=400,
                detail=f"Student registration requires an institutional email ({', '.join(settings.institutional_domains_list)}).",
            )

    # External MSME/NGO partners require incubation admin approval
    approval_status = "pending" if role_name in {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER} else "approved"

    user = User(
        email=email_lower,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        role_id=role.id,
        department_id=payload.department_id,
        is_active=True,
        is_verified=True,
        approval_status=approval_status,
    )
    db.add(user)
    db.flush()

    if role_name == ROLE_STUDENT:
        roll_no = (payload.roll_number or f"24VR1A{user.id:04d}").strip()
        if db.query(StudentProfile).filter(StudentProfile.roll_number == roll_no).first():
            roll_no = f"{roll_no}-{user.id}"
        db.add(
            StudentProfile(
                user_id=user.id,
                roll_number=roll_no,
                program=payload.program or "B.Tech",
                year_of_study=payload.year_of_study or 3,
            )
        )
    elif role_name == ROLE_FACULTY:
        emp_id = (payload.employee_id or f"VRS-FAC-{user.id:04d}").strip()
        if db.query(FacultyProfile).filter(FacultyProfile.employee_id == emp_id).first():
            emp_id = f"{emp_id}-{user.id}"
        db.add(
            FacultyProfile(
                user_id=user.id,
                employee_id=emp_id,
                designation=payload.designation or "Assistant Professor",
            )
        )
    elif role_name in {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}:
        db.add(
            PartnerProfile(
                user_id=user.id,
                organization_name=payload.organization_name or payload.full_name,
                partner_type="NGO" if role_name == ROLE_NGO_PARTNER else "MSME",
                industry_sector=payload.industry_sector or "Technology & Social Impact",
            )
        )

    record_audit_log(
        db,
        "USER_REGISTERED",
        "User",
        user.id,
        f"Registered {email_lower} as {role_name} (status: {approval_status})",
        actor=user,
        ip_address=get_client_ip(request),
    )

    notify_user(
        db,
        user.id,
        title="Welcome to SEEDS Incubation Portal",
        message=(
            "Your external partner account is pending Incubation Admin verification."
            if approval_status == "pending"
            else "Your SEEDS account has been activated. You can now submit ideas and collaborate."
        ),
        notification_type="ACCOUNT",
        link_url="/login",
        email_recipient=(user.email, user.full_name),
        email_subject="SEEDS Account Registration Confirmation",
        email_metadata=[
            ("University", settings.UNIVERSITY_NAME),
            ("Role", role.display_name),
            ("Account Status", approval_status.upper()),
        ],
    )
    db.commit()

    user_loaded = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
            joinedload(User.student_profile),
            joinedload(User.faculty_profile),
            joinedload(User.partner_profile),
        )
        .filter(User.id == user.id)
        .first()
    )

    if approval_status == "pending":
        return {
            "requires_approval": True,
            "message": "Registration successful. Your partner account is pending Incubation Admin approval.",
            "user": serialize_user(user_loaded),
        }

    token, jti, expires_at = create_access_token(str(user.id), role.name)
    db.add(UserSession(user_id=user.id, jti=jti, expires_at=expires_at))
    db.commit()
    return {
        "requires_approval": False,
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user_loaded),
    }


@router.post("/login", response_model=AuthTokenResponse, dependencies=[Depends(rate_limit_auth)])
def login(payload: UserLoginRequest, request: Request, db: Session = Depends(get_db)):
    email_lower = payload.email.lower().strip()
    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
            joinedload(User.student_profile),
            joinedload(User.faculty_profile),
            joinedload(User.partner_profile),
        )
        .filter(User.email == email_lower)
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account has been deactivated.")
    if user.approval_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Partner account is currently '{user.approval_status}'. Awaiting Incubation Admin approval.",
        )

    token, jti, expires_at = create_access_token(str(user.id), user.role.name)
    db.add(UserSession(user_id=user.id, jti=jti, expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(db, "USER_LOGIN", "User", user.id, f"User {user.email} logged in", actor=user, ip_address=get_client_ip(request))
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        jti = payload.get("jti")
        if jti:
            session = db.query(UserSession).filter(UserSession.jti == jti).first()
            if session:
                session.is_revoked = True
                db.commit()
    return {"message": "Logged out successfully."}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.department_id is not None:
        current_user.department_id = payload.department_id

    if current_user.student_profile:
        if payload.skills is not None:
            current_user.student_profile.skills = payload.skills
        if payload.bio is not None:
            current_user.student_profile.bio = payload.bio
    if current_user.faculty_profile:
        if payload.specialization is not None:
            current_user.faculty_profile.specialization = payload.specialization
        if payload.office_room is not None:
            current_user.faculty_profile.office_room = payload.office_room
    if current_user.partner_profile:
        if payload.organization_name is not None:
            current_user.partner_profile.organization_name = payload.organization_name
        if payload.industry_sector is not None:
            current_user.partner_profile.industry_sector = payload.industry_sector
        if payload.website is not None:
            current_user.partner_profile.website = payload.website
        if payload.location is not None:
            current_user.partner_profile.location = payload.location

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@router.post("/forgot-password", dependencies=[Depends(rate_limit_auth)])
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if user:
        token = secrets.token_urlsafe(24)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token=token,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
            )
        )
        html_body = render_seeds_email_html(
            recipient_name=user.full_name,
            title="SEEDS Password Reset Request",
            body_paragraphs=[
                "A password reset was requested for your SEEDS Campus Incubation account.",
                f"Use this reset token in the Reset Password screen: {token}",
            ],
            metadata_items=[("Reset Token", token), ("Valid For", "2 Hours")],
            cta_label="Reset Password",
            cta_url=f"{settings.FRONTEND_URL}/forgot-password?token={token}",
        )
        send_email_or_outbox(db, user.email, user.full_name, "SEEDS Password Reset Instructions", html_body)
        db.commit()
    return {"message": "If an account with that email exists, password reset instructions have been sent (check Email Outbox in demo mode)."}


@router.post("/reset-password", dependencies=[Depends(rate_limit_auth)])
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    record = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token == payload.token, PasswordResetToken.is_used == False)
        .first()
    )
    if not record:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token.")
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired.")

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.password_hash = hash_password(payload.new_password)
    record.is_used = True
    db.commit()
    return {"message": "Password reset successfully. You may now sign in with your new password."}
