"""MongoDB-native authentication and profile API routes."""

from datetime import datetime, timedelta, timezone
import secrets

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import ROLE_FACULTY, ROLE_MSME_PARTNER, ROLE_NGO_PARTNER, ROLE_STUDENT, bearer_scheme, get_client_ip, get_current_user
from app.core.security import create_access_token, decode_access_token, hash_password, rate_limit_auth, verify_password
from app.schemas.schemas import AuthTokenResponse, ForgotPasswordRequest, ProfileUpdateRequest, ResetPasswordRequest, UserLoginRequest, UserRegisterRequest

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _next_id(db: Database, collection: str) -> int:
    result = db["counters"].find_one_and_update({"_id": collection}, {"$inc": {"seq": 1}}, upsert=True, return_document=True)
    return result["seq"]


def _serialize_user(db: Database, user: dict) -> dict:
    department = db["departments"].find_one({"id": user.get("department_id")}) if user.get("department_id") is not None else None
    profile = {}
    if user.get("role_name") == "STUDENT":
        p = db["student_profiles"].find_one({"user_id": user["_id"]})
        if p:
            profile = {k: p.get(k) for k in ("roll_number", "program", "year_of_study", "section", "skills", "bio")}
    elif user.get("role_name") in {"FACULTY", "LAB_ADMIN", "INCUBATION_ADMIN", "SUPER_ADMIN"}:
        p = db["faculty_profiles"].find_one({"user_id": user["_id"]})
        if p:
            profile = {k: p.get(k) for k in ("employee_id", "designation", "specialization", "office_room", "is_available_mentor")}
    elif user.get("role_name") in {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}:
        p = db["partner_profiles"].find_one({"user_id": user["_id"]})
        if p:
            profile = {k: p.get(k) for k in ("organization_name", "partner_type", "industry_sector", "website", "registration_number", "location", "focus_areas")}
    created = user.get("created_at")
    return {
        "id": user.get("id"),
        "email": user["email"],
        "full_name": user["full_name"],
        "phone": user.get("phone", ""),
        "role_name": user.get("role_name", ""),
        "role_display": user.get("role_display", ""),
        "department_id": user.get("department_id"),
        "department_code": department.get("code") if department else None,
        "department_name": department.get("name") if department else None,
        "is_active": user.get("is_active", True),
        "approval_status": user.get("approval_status", "approved"),
        "is_demo_account": user.get("is_demo_account", False),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
        "profile_details": profile,
    }


def _record(db: Database, action: str, entity_type: str, entity_id, description: str, actor: dict | None = None, ip_address: str = "unknown"):
    db["audit_logs"].insert_one({"action": action, "entity_type": entity_type, "entity_id": str(entity_id), "description": description, "actor_id": str(actor["_id"]) if actor else None, "ip_address": ip_address, "created_at": datetime.now(timezone.utc)})


@router.get("/meta")
def get_auth_meta(db: Database = Depends(get_db)):
    setting = db["system_settings"].find_one({"key": "require_institutional_email"})
    required = setting.get("value", "false").lower() == "true" if setting else settings.REQUIRE_INSTITUTIONAL_EMAIL
    departments = list(db["departments"].find({"is_active": True}).sort("code", 1))
    return {
        "university_name": settings.UNIVERSITY_NAME,
        "require_institutional_email": required,
        "institutional_domains": settings.institutional_domains_list,
        "departments": [{"id": d["id"], "code": d["code"], "name": d["name"], "building": d.get("building", "")} for d in departments],
        "registerable_roles": [
            {"name": "STUDENT", "display_name": "Student Innovator"},
            {"name": "FACULTY", "display_name": "Faculty Reviewer & Mentor"},
            {"name": "MSME_PARTNER", "display_name": "MSME Industry Partner"},
            {"name": "NGO_PARTNER", "display_name": "NGO Social Partner"},
        ],
    }


@router.get("/demo-accounts")
def list_demo_accounts(db: Database = Depends(get_db)):
    users = list(db["users"].find({"is_demo_account": True, "is_active": True}).sort("id", 1))
    accounts = [{"id": u["id"], "email": u["email"], "full_name": u["full_name"], "role_name": u["role_name"], "role_display": u.get("role_display", ""), "department_code": (db["departments"].find_one({"id": u.get("department_id")}) or {}).get("code") } for u in users]
    return {"accounts": accounts}


@router.post("/demo-switch/{user_id}", response_model=AuthTokenResponse)
def demo_switch(user_id: int, request: Request, db: Database = Depends(get_db)):
    user = db["users"].find_one({"id": user_id, "is_demo_account": True, "is_active": True})
    if not user:
        raise HTTPException(status_code=404, detail="Demo account not found.")
    token, jti, expires_at = create_access_token(str(user["_id"]), user["role_name"])
    db["user_sessions"].insert_one({"user_id": user["_id"], "jti": jti, "is_revoked": False, "expires_at": expires_at, "created_at": datetime.now(timezone.utc)})
    db["users"].update_one({"_id": user["_id"]}, {"$set": {"last_login_at": datetime.now(timezone.utc)}})
    _record(db, "DEMO_ROLE_SWITCH", "User", user["id"], f"Switched to demo role {user['role_name']}", user, get_client_ip(request))
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(db, user)}


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit_auth)])
def register(payload: UserRegisterRequest, request: Request, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    if db["users"].find_one({"email": email}):
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    role_name = payload.role_name.upper().strip()
    if role_name not in {ROLE_STUDENT, ROLE_FACULTY, ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}:
        raise HTTPException(status_code=400, detail="Self-registration is allowed only for STUDENT, FACULTY, MSME_PARTNER, or NGO_PARTNER.")

    setting = db["system_settings"].find_one({"key": "require_institutional_email"})
    required = setting.get("value", "false").lower() == "true" if setting else settings.REQUIRE_INSTITUTIONAL_EMAIL
    if role_name == ROLE_STUDENT and required and email.split("@")[-1] not in settings.institutional_domains_list:
        raise HTTPException(status_code=400, detail="Student registration requires an institutional email.")

    approval_status = "pending" if role_name in {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER} else "approved"
    user_id = _next_id(db, "users")
    now = datetime.now(timezone.utc)
    role_display = {ROLE_STUDENT: "Student Innovator", ROLE_FACULTY: "Faculty Reviewer & Mentor", ROLE_MSME_PARTNER: "MSME Industry Partner", ROLE_NGO_PARTNER: "NGO Social Partner"}[role_name]
    user = {"_id": ObjectId(), "id": user_id, "email": email, "password_hash": hash_password(payload.password), "full_name": payload.full_name.strip(), "phone": payload.phone.strip(), "role_name": role_name, "role_display": role_display, "department_id": payload.department_id, "is_active": True, "is_verified": True, "approval_status": approval_status, "is_demo_account": False, "created_at": now, "updated_at": now}
    db["users"].insert_one(user)

    if role_name == ROLE_STUDENT:
        db["student_profiles"].insert_one({"_id": ObjectId(), "user_id": user["_id"], "roll_number": payload.roll_number or f"24VR1A{user_id:04d}", "program": payload.program or "B.Tech", "year_of_study": payload.year_of_study or 3, "section": "A", "skills": "", "bio": "", "created_at": now, "updated_at": now})
    elif role_name == ROLE_FACULTY:
        db["faculty_profiles"].insert_one({"_id": ObjectId(), "user_id": user["_id"], "employee_id": payload.employee_id or f"VRS-FAC-{user_id:04d}", "designation": payload.designation or "Assistant Professor", "specialization": "", "office_room": "", "is_available_mentor": True, "created_at": now, "updated_at": now})
    elif role_name in {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}:
        db["partner_profiles"].insert_one({"_id": ObjectId(), "user_id": user["_id"], "organization_name": payload.organization_name or payload.full_name, "partner_type": "NGO" if role_name == ROLE_NGO_PARTNER else "MSME", "industry_sector": payload.industry_sector or "Technology & Social Impact", "website": "", "registration_number": "", "location": "", "focus_areas": "", "created_at": now, "updated_at": now})

    _record(db, "USER_REGISTERED", "User", user_id, f"Registered {email} as {role_name}", user, get_client_ip(request))
    db["notifications"].insert_one({"recipient_id": user["_id"], "title": "Welcome to SEEDS Incubation Portal", "message": "Your account registration was received.", "notification_type": "ACCOUNT", "is_read": False, "created_at": now})

    if approval_status == "pending":
        return {"requires_approval": True, "message": "Registration successful. Your partner account is pending Incubation Admin approval.", "user": _serialize_user(db, user)}
    token, jti, expires_at = create_access_token(str(user["_id"]), role_name)
    db["user_sessions"].insert_one({"user_id": user["_id"], "jti": jti, "is_revoked": False, "expires_at": expires_at, "created_at": now})
    return {"requires_approval": False, "access_token": token, "token_type": "bearer", "user": _serialize_user(db, user)}


@router.post("/login", response_model=AuthTokenResponse, dependencies=[Depends(rate_limit_auth)])
def login(payload: UserLoginRequest, request: Request, db: Database = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db["users"].find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail="Your account has been deactivated.")
    if user.get("approval_status", "approved") != "approved":
        raise HTTPException(status_code=403, detail="Partner account is pending approval.")
    token, jti, expires_at = create_access_token(str(user["_id"]), user["role_name"])
    db["user_sessions"].insert_one({"user_id": user["_id"], "jti": jti, "is_revoked": False, "expires_at": expires_at, "created_at": datetime.now(timezone.utc)})
    db["users"].update_one({"_id": user["_id"]}, {"$set": {"last_login_at": datetime.now(timezone.utc)}})
    _record(db, "USER_LOGIN", "User", user["id"], f"User {email} logged in", user, get_client_ip(request))
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(db, user)}


@router.post("/logout")
def logout(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), current_user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        jti = payload.get("jti")
        if jti:
            db["user_sessions"].update_one({"jti": jti}, {"$set": {"is_revoked": True}})
    return {"message": "Logged out successfully."}


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    return _serialize_user(db, current_user)


@router.put("/profile")
def update_profile(payload: ProfileUpdateRequest, current_user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    updates = {}
    if payload.full_name: updates["full_name"] = payload.full_name.strip()
    if payload.phone is not None: updates["phone"] = payload.phone.strip()
    if payload.department_id is not None: updates["department_id"] = payload.department_id
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)
        db["users"].update_one({"_id": current_user["_id"]}, {"$set": updates})
    role_name = current_user["role_name"]
    profile_updates = {k: v for k, v in {"skills": payload.skills, "bio": payload.bio, "specialization": payload.specialization, "office_room": payload.office_room, "organization_name": payload.organization_name, "industry_sector": payload.industry_sector, "website": payload.website, "location": payload.location}.items() if v is not None}
    if profile_updates:
        collection = "student_profiles" if role_name == "STUDENT" else "faculty_profiles" if role_name in {"FACULTY", "LAB_ADMIN", "INCUBATION_ADMIN", "SUPER_ADMIN"} else "partner_profiles"
        db[collection].update_one({"user_id": current_user["_id"]}, {"$set": profile_updates})
    updated = db["users"].find_one({"_id": current_user["_id"]})
    return _serialize_user(db, updated)


@router.post("/forgot-password", dependencies=[Depends(rate_limit_auth)])
def forgot_password(payload: ForgotPasswordRequest, db: Database = Depends(get_db)):
    user = db["users"].find_one({"email": payload.email.lower().strip()})
    if user:
        token = secrets.token_urlsafe(24)
        db["password_resets"].insert_one({"_id": ObjectId(), "user_id": user["_id"], "token": token, "is_used": False, "expires_at": datetime.now(timezone.utc) + timedelta(hours=2), "created_at": datetime.now(timezone.utc)})
    return {"message": "If an account with that email exists, password reset instructions have been sent."}


@router.post("/reset-password", dependencies=[Depends(rate_limit_auth)])
def reset_password(payload: ResetPasswordRequest, db: Database = Depends(get_db)):
    record = db["password_resets"].find_one({"token": payload.token, "is_used": False})
    if not record:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token.")
    expires = record["expires_at"]
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired.")
    db["users"].update_one({"_id": record["user_id"]}, {"$set": {"password_hash": hash_password(payload.new_password), "updated_at": datetime.now(timezone.utc)}})
    db["password_resets"].update_one({"_id": record["_id"]}, {"$set": {"is_used": True}})
    return {"message": "Password reset successfully. You may now sign in with your new password."}
