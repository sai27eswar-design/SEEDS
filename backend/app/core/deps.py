"""Authentication and Role-Based Access Control (RBAC) FastAPI dependencies."""

from typing import Iterable
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.users import User, UserSession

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


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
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
        session = db.query(UserSession).filter(UserSession.jti == jti).first()
        if session and session.is_revoked:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out.")

    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
            joinedload(User.student_profile),
            joinedload(User.faculty_profile),
            joinedload(User.partner_profile),
        )
        .filter(User.id == int(user_id))
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")
    if user.approval_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account approval status is '{user.approval_status}'. Please wait for incubation admin approval.",
        )
    return user


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if not credentials or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials=credentials, db=db)
    except HTTPException:
        return None


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        user_role = current_user.role.name if current_user.role else ""
        if user_role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied for role '{user_role}'. Required role: {', '.join(sorted(allowed))}.",
            )
        return current_user

    return _checker


def get_client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
