"""Authentication and Role-Based Access Control dependencies for MongoDB."""

from typing import Iterable
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database
from bson import ObjectId

from app.core.database import get_db
from app.core.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)

# Role constants
ROLE_STUDENT = "STUDENT"
ROLE_FACULTY = "FACULTY"
ROLE_LAB_ADMIN = "LAB_ADMIN"
ROLE_INCUBATION_ADMIN = "INCUBATION_ADMIN"
ROLE_MSME_PARTNER = "MSME_PARTNER"
ROLE_NGO_PARTNER = "NGO_PARTNER"
ROLE_SUPER_ADMIN = "SUPER_ADMIN"

STAFF_ROLES = {ROLE_FACULTY, ROLE_LAB_ADMIN, ROLE_INCUBATION_ADMIN, ROLE_SUPER_ADMIN}
APPROVAL_ROLES = {ROLE_FACULTY, ROLE_INCUBATION_ADMIN, ROLE_SUPER_ADMIN}
LAB_APPROVAL_ROLES = {ROLE_LAB_ADMIN, ROLE_FACULTY, ROLE_INCUBATION_ADMIN, ROLE_SUPER_ADMIN}
PARTNER_ROLES = {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}
ADMIN_ROLES = {ROLE_INCUBATION_ADMIN, ROLE_SUPER_ADMIN}


def _object_id_or_int(value: str) -> list:
    values = [value]
    try:
        values.append(int(value))
    except (TypeError, ValueError):
        pass
    if ObjectId.is_valid(value):
        values.append(ObjectId(value))
    return values


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Database = Depends(get_db),
) -> dict:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    jti = payload.get("jti")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")

    if jti:
        session = db["user_sessions"].find_one({"jti": jti})
        if session and session.get("is_revoked"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out.")

    candidates = _object_id_or_int(str(user_id))
    user = db["users"].find_one(
        {"$or": [{"_id": candidate} for candidate in candidates] + [{"id": candidate} for candidate in candidates]}
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found.")
    if not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")
    if user.get("approval_status", "approved") != "approved":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account approval status is not approved.")

    role_name = user.get("role_name", "")
    if role_name == "STUDENT":
        user["student_profile"] = db["student_profiles"].find_one({"user_id": user["_id"]})
    elif role_name == "FACULTY" or role_name.endswith("ADMIN") or role_name == "LAB_ADMIN":
        user["faculty_profile"] = db["faculty_profiles"].find_one({"user_id": user["_id"]})
    if role_name in {ROLE_MSME_PARTNER, ROLE_NGO_PARTNER}:
        user["partner_profile"] = db["partner_profiles"].find_one({"user_id": user["_id"]})
    return user


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), db: Database = Depends(get_db)
):
    if not credentials or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials=credentials, db=db)
    except HTTPException:
        return None


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _checker(current_user: dict = Depends(get_current_user)) -> dict:
        role_name = current_user.get("role_name", "")
        if role_name not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied for role '{role_name}'. Required role: {', '.join(sorted(allowed))}.",
            )
        return current_user

    return _checker


def get_client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
