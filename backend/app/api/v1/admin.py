"""Incubation Admin & Super Admin endpoints: analytics, exports (CSV/PDF), user/partner verification, departments, audit logs, and settings."""

import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.v1.serializers import serialize_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import (
    ADMIN_ROLES,
    STAFF_ROLES,
    get_client_ip,
    require_roles,
)
from app.models.labs import Equipment, EquipmentAllocation, LabRequest, Laboratory
from app.models.partners import CollaborationRequest, PartnerEvaluation
from app.models.projects import Project, ProjectCategory
from app.models.system import AuditLog, SystemSetting
from app.models.users import Department, Role, User
from app.schemas.schemas import DepartmentCreate
from app.services.audit import record_audit_log
from app.services.notifications import notify_user

router = APIRouter(prefix="/admin", tags=["Incubation Administration & Analytics"])
settings = get_settings()


@router.get("/analytics", summary="Campus innovation, lab utilization, and collaboration analytics")
def get_analytics(
    current_user: User = Depends(require_roles(STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    projects = db.query(Project).options(joinedload(Project.department), joinedload(Project.category)).all()
    equipment_items = db.query(Equipment).all()
    labs = db.query(Laboratory).all()
    collaborations = db.query(CollaborationRequest).all()
    evaluations = db.query(PartnerEvaluation).all()
    pending_partners = db.query(User).filter(User.approval_status == "pending").count()
    lab_requests_pending = db.query(LabRequest).filter(LabRequest.status.in_(["PENDING_FACULTY", "PENDING_LAB_ADMIN"])).count()

    total_projects = len(projects)
    by_stage = {"SEED": 0, "SPROUT": 0, "SAPLING": 0, "HARVEST": 0}
    by_status: dict[str, int] = {}
    by_department: dict[str, int] = {}
    by_category: dict[str, int] = {}

    for p in projects:
        by_stage[p.lifecycle_stage] = by_stage.get(p.lifecycle_stage, 0) + 1
        by_status[p.status] = by_status.get(p.status, 0) + 1
        dept_code = p.department.code if p.department else "OTHER"
        by_department[dept_code] = by_department.get(dept_code, 0) + 1
        cat_name = p.category.name if p.category else "Other"
        by_category[cat_name] = by_category.get(cat_name, 0) + 1

    total_units = sum(e.total_quantity for e in equipment_items)
    available_units = sum(e.available_stock for e in equipment_items)
    reserved_units = sum(e.reserved_stock for e in equipment_items)

    return {
        "kpis": {
            "total_projects": total_projects,
            "pending_reviews": by_status.get("SUBMITTED", 0) + by_status.get("UNDER_REVIEW", 0),
            "approved_projects": sum(1 for p in projects if p.lifecycle_stage in {"SPROUT", "SAPLING", "HARVEST"}),
            "rejected_projects": by_status.get("REJECTED", 0),
            "prototype_ready": by_stage.get("SAPLING", 0) + by_stage.get("HARVEST", 0),
            "active_collaborations": len(collaborations),
            "total_evaluations": len(evaluations),
            "pending_lab_requests": lab_requests_pending,
            "pending_partner_approvals": pending_partners,
            "total_laboratories": len(labs),
            "total_equipment_units": total_units,
            "available_equipment_units": available_units,
            "reserved_equipment_units": reserved_units,
            "lab_utilization_percent": round((reserved_units / max(1, total_units)) * 100, 1),
        },
        "charts": {
            "by_stage": [{"stage": k, "count": v} for k, v in by_stage.items()],
            "by_department": [{"department": k, "count": v} for k, v in sorted(by_department.items())],
            "by_category": [{"category": k, "count": v} for k, v in sorted(by_category.items(), key=lambda x: x[1], reverse=True)],
            "by_status": [{"status": k, "count": v} for k, v in by_status.items()],
        },
    }


@router.get("/users", summary="List all registered users and pending partners")
def list_users(
    role: str = "",
    approval_status: str = "",
    current_user: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    q = db.query(User).options(
        joinedload(User.role),
        joinedload(User.department),
        joinedload(User.student_profile),
        joinedload(User.faculty_profile),
        joinedload(User.partner_profile),
    )
    if role:
        q = q.join(User.role).filter(Role.name == role.upper())
    if approval_status:
        q = q.filter(User.approval_status == approval_status.lower())
    users = q.order_by(User.created_at.desc()).all()
    return [serialize_user(u) for u in users]


@router.post("/users/{user_id}/approve", summary="Approve or reject an external partner account")
def verify_partner_account(
    user_id: int,
    decision: str,
    request: Request,
    current_user: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    dec = decision.lower().strip()
    if dec not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'.")

    user.approval_status = dec
    notify_user(
        db,
        user.id,
        title=f"Partner Account {dec.capitalize()}",
        message=f"Your SEEDS Partner account has been {dec} by Incubation Admin {current_user.full_name}.",
        notification_type="ACCOUNT_APPROVAL",
        link_url="/login",
        email_recipient=(user.email, user.full_name),
        email_subject=f"SEEDS Partner Account {dec.capitalize()}",
    )
    record_audit_log(db, f"USER_{dec.upper()}", "User", user.id, f"Partner {user.email} marked {dec}", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    return {"id": user.id, "approval_status": user.approval_status}


@router.post("/users/{user_id}/toggle-active", summary="Activate or deactivate a user account")
def toggle_user_active(
    user_id: int,
    request: Request,
    current_user: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own active admin account.")
    user.is_active = not user.is_active
    record_audit_log(db, "USER_ACTIVE_TOGGLED", "User", user.id, f"is_active={user.is_active}", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.get("/departments", summary="List campus departments")
def list_departments(db: Session = Depends(get_db)):
    depts = db.query(Department).order_by(Department.code).all()
    return [
        {
            "id": d.id,
            "code": d.code,
            "name": d.name,
            "head_name": d.head_name,
            "building": d.building,
            "is_active": d.is_active,
        }
        for d in depts
    ]


@router.post("/departments", summary="Create a new campus department")
def create_department(
    payload: DepartmentCreate,
    request: Request,
    current_user: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    code = payload.code.upper().strip()
    if db.query(Department).filter(Department.code == code).first():
        raise HTTPException(status_code=400, detail="Department code already exists.")
    dept = Department(code=code, name=payload.name.strip(), head_name=payload.head_name.strip(), building=payload.building.strip())
    db.add(dept)
    record_audit_log(db, "DEPARTMENT_CREATED", "Department", code, dept.name, actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    db.refresh(dept)
    return dept


@router.get("/audit-logs", summary="View administrative and approval audit logs")
def list_audit_logs(
    limit: int = 100,
    current_user: User = Depends(require_roles(STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 250)).all()
    return [
        {
            "id": log.id,
            "actor_email": log.actor_email,
            "actor_role": log.actor_role,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "details": log.details,
            "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/settings", summary="Get configurable platform settings")
def get_system_settings(
    current_user: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).all()
    mapping = {r.key: r.value for r in rows}
    return {
        "require_institutional_email": mapping.get("require_institutional_email", str(settings.REQUIRE_INSTITUTIONAL_EMAIL).lower()) == "true",
        "university_name": settings.UNIVERSITY_NAME,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "smtp_configured": bool(settings.SMTP_HOST and settings.SMTP_USER),
    }


@router.put("/settings", summary="Update configurable platform settings")
def update_system_settings(
    require_institutional_email: bool,
    request: Request,
    current_user: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    setting = db.query(SystemSetting).filter(SystemSetting.key == "require_institutional_email").first()
    val = "true" if require_institutional_email else "false"
    if setting:
        setting.value = val
    else:
        db.add(SystemSetting(key="require_institutional_email", value=val, description="Require institutional email domain for student registration"))
    record_audit_log(db, "SETTINGS_UPDATED", "SystemSetting", "require_institutional_email", f"Set to {val}", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    return {"require_institutional_email": require_institutional_email}


@router.get("/export/csv", summary="Export campus innovation project report as CSV")
def export_projects_csv(
    current_user: User = Depends(require_roles(STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    projects = (
        db.query(Project)
        .options(joinedload(Project.department), joinedload(Project.category), joinedload(Project.mentor))
        .order_by(Project.created_at.desc())
        .all()
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Reference ID",
            "Approval Ref",
            "Title",
            "Department",
            "Category",
            "Team Name",
            "Team Leader",
            "Mentor",
            "Lifecycle Stage",
            "Status",
            "Estimated Budget (INR)",
            "Public Discoverable",
            "Demo Seed",
        ]
    )
    for p in projects:
        writer.writerow(
            [
                p.reference_id,
                p.approval_reference_id or "",
                p.title,
                p.department.code if p.department else "",
                p.category.name if p.category else "",
                p.team_name,
                p.team_leader_name,
                p.mentor.full_name if p.mentor else "",
                p.lifecycle_stage,
                p.status,
                p.estimated_budget,
                "Yes" if p.is_public_discoverable else "No",
                "Demo" if p.is_demo_seed else "Institutional",
            ]
        )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=seeds_campus_projects_report.csv"},
    )


@router.get("/export/pdf", summary="Export campus innovation summary report as PDF")
def export_projects_pdf(
    current_user: User = Depends(require_roles(STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    projects = (
        db.query(Project)
        .options(joinedload(Project.department), joinedload(Project.category))
        .order_by(Project.created_at.desc())
        .all()
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("SEEDS - Student Entrepreneurship & Education Development System", styles["Title"]),
        Paragraph(f"{settings.UNIVERSITY_NAME} | Campus Incubation Report", styles["Heading3"]),
        Spacer(1, 12),
    ]

    table_data = [["Ref ID", "Project Title", "Dept", "Stage", "Status", "Budget (INR)"]]
    for p in projects:
        table_data.append(
            [
                p.reference_id,
                p.title[:40] + ("..." if len(p.title) > 40 else ""),
                p.department.code if p.department else "-",
                p.lifecycle_stage,
                p.status,
                f"{int(p.estimated_budget):,}",
            ]
        )

    table = Table(table_data, repeatRows=1, colWidths=[85, 190, 45, 55, 90, 65])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#124734")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9F6")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=seeds_campus_incubation_report.pdf"},
    )
