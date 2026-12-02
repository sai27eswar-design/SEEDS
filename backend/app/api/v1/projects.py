"""Project submission, tracking, file upload/download, faculty review, and lifecycle management API."""

from pathlib import Path
import secrets
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.v1.serializers import serialize_project
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import (
    APPROVAL_ROLES,
    PARTNER_ROLES,
    ROLE_STUDENT,
    STAFF_ROLES,
    get_client_ip,
    get_current_user,
    require_roles,
)
from app.models.labs import Equipment, EquipmentAllocation, LabRequest, Laboratory
from app.models.projects import (
    Project,
    ProjectAttachment,
    ProjectCategory,
    ProjectMember,
    ProjectReview,
    ProjectStatusHistory,
)
from app.models.users import Department, User
from app.schemas.schemas import (
    ProjectCreateRequest,
    ProjectReviewActionRequest,
    ProjectStageUpdateRequest,
    ProjectUpdateRequest,
)
from app.services.ai_service import categorize_project, summarize_project
from app.services.audit import record_audit_log
from app.services.id_generator import (
    generate_approval_reference_id,
    generate_lab_permission_id,
    generate_project_reference_id,
)
from app.services.notifications import format_utc_date, notify_user

router = APIRouter(prefix="/projects", tags=["Projects"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".docx", ".txt", ".csv"}
STAGE_COMPLETION = {"SEED": 25, "SPROUT": 50, "SAPLING": 75, "HARVEST": 100}


def _project_query(db: Session):
    return db.query(Project).options(
        joinedload(Project.department),
        joinedload(Project.category),
        joinedload(Project.owner),
        joinedload(Project.mentor),
        joinedload(Project.preferred_lab),
        joinedload(Project.members),
        joinedload(Project.attachments),
        joinedload(Project.reviews).joinedload(ProjectReview.reviewer),
        joinedload(Project.status_history).joinedload(ProjectStatusHistory.actor),
        joinedload(Project.lab_requests).joinedload(LabRequest.laboratory),
        joinedload(Project.lab_requests).joinedload(LabRequest.allocations).joinedload(EquipmentAllocation.equipment),
        joinedload(Project.evaluations),
    )


@router.get("/categories", summary="List project categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(ProjectCategory).order_by(ProjectCategory.id).all()
    return [{"id": c.id, "name": c.name, "slug": c.slug, "description": c.description} for c in cats]


@router.get("/public", summary="Public Innovation Showcase (approved & publicly discoverable projects)")
def list_public_projects(
    search: str = "",
    category_id: Optional[int] = None,
    department_id: Optional[int] = None,
    stage: str = "",
    db: Session = Depends(get_db),
):
    q = _project_query(db).filter(
        Project.is_public_discoverable == True,
        Project.lifecycle_stage.in_(["SPROUT", "SAPLING", "HARVEST"]),
    )
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Project.title.ilike(term),
                Project.description.ilike(term),
                Project.technologies_used.ilike(term),
                Project.reference_id.ilike(term),
            )
        )
    if category_id:
        q = q.filter(Project.category_id == category_id)
    if department_id:
        q = q.filter(Project.department_id == department_id)
    if stage:
        q = q.filter(Project.lifecycle_stage == stage.upper())

    projects = q.order_by(Project.is_featured.desc(), Project.created_at.desc()).all()
    return [serialize_project(p, hide_confidential=True) for p in projects]


@router.get("/mentors", summary="List available faculty mentors")
def list_faculty_mentors(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mentors = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department), joinedload(User.faculty_profile))
        .join(User.role)
        .filter(User.is_active == True, User.role.has(name="FACULTY"))
        .all()
    )
    return [
        {
            "id": m.id,
            "full_name": m.full_name,
            "email": m.email,
            "department_code": m.department.code if m.department else "",
            "department_name": m.department.name if m.department else "",
            "designation": m.faculty_profile.designation if m.faculty_profile else "Faculty Mentor",
            "specialization": m.faculty_profile.specialization if m.faculty_profile else "",
            "office_room": m.faculty_profile.office_room if m.faculty_profile else "",
        }
        for m in mentors
    ]


@router.get("", summary="List projects scoped to current user role")
def list_projects(
    search: str = "",
    status_filter: str = Query(default="", alias="status"),
    stage: str = "",
    category_id: Optional[int] = None,
    department_id: Optional[int] = None,
    mine_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role_name = current_user.role.name
    q = _project_query(db)

    if role_name == ROLE_STUDENT or mine_only:
        q = q.filter(Project.owner_id == current_user.id)
    elif role_name in PARTNER_ROLES:
        # Partners only see approved & explicitly public discoverable projects (Sapling/Harvest or cleared)
        q = q.filter(
            Project.is_public_discoverable == True,
            Project.lifecycle_stage.in_(["SAPLING", "HARVEST"]),
        )
    elif role_name not in STAFF_ROLES:
        raise HTTPException(status_code=403, detail="Unauthorized role.")

    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Project.title.ilike(term),
                Project.reference_id.ilike(term),
                Project.team_name.ilike(term),
                Project.technologies_used.ilike(term),
                Project.problem_statement.ilike(term),
            )
        )
    if status_filter:
        q = q.filter(Project.status == status_filter.upper())
    if stage:
        q = q.filter(Project.lifecycle_stage == stage.upper())
    if category_id:
        q = q.filter(Project.category_id == category_id)
    if department_id:
        q = q.filter(Project.department_id == department_id)

    total = q.count()
    items = (
        q.order_by(Project.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    hide_conf = role_name in PARTNER_ROLES
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [serialize_project(p, hide_confidential=hide_conf) for p in items],
    }


@router.post("", status_code=status.HTTP_201_CREATED, summary="Submit a new student innovation proposal")
def create_project(
    payload: ProjectCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles([ROLE_STUDENT, *STAFF_ROLES])),
    db: Session = Depends(get_db),
):
    if not db.query(Department).filter(Department.id == payload.department_id).first():
        raise HTTPException(status_code=400, detail="Selected department does not exist.")
    if not db.query(ProjectCategory).filter(ProjectCategory.id == payload.category_id).first():
        raise HTTPException(status_code=400, detail="Selected category does not exist.")

    ref_id = generate_project_reference_id(db)
    initial_status = "DRAFT" if payload.is_draft else "SUBMITTED"

    project = Project(
        reference_id=ref_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        department_id=payload.department_id,
        team_name=payload.team_name.strip(),
        team_leader_name=payload.team_leader_name.strip(),
        contact_email=payload.contact_email.lower().strip(),
        owner_id=current_user.id,
        problem_statement=payload.problem_statement.strip(),
        proposed_solution=payload.proposed_solution.strip(),
        category_id=payload.category_id,
        technologies_used=payload.technologies_used.strip(),
        innovation_description=payload.innovation_description.strip(),
        expected_impact=payload.expected_impact.strip(),
        project_objectives=payload.project_objectives.strip(),
        preferred_lab_id=payload.preferred_lab_id,
        required_components=payload.required_components.strip(),
        expected_usage_duration=payload.expected_usage_duration.strip(),
        preferred_dates=payload.preferred_dates.strip(),
        additional_requirements=payload.additional_requirements.strip(),
        estimated_budget=payload.estimated_budget,
        funding_requirements=payload.funding_requirements.strip(),
        lifecycle_stage="SEED",
        status=initial_status,
        completion_percentage=25,
    )
    db.add(project)
    db.flush()

    for m in payload.members:
        if m.name.strip():
            db.add(
                ProjectMember(
                    project_id=project.id,
                    name=m.name.strip(),
                    roll_number=m.roll_number.strip(),
                    email=m.email.strip(),
                    role_in_team=m.role_in_team.strip() or "Member",
                )
            )

    # Create Lab Request if equipment items were selected
    if payload.requested_equipment:
        lab_id = payload.preferred_lab_id
        if not lab_id:
            first_eq = db.query(Equipment).filter(Equipment.id == payload.requested_equipment[0].equipment_id).first()
            if first_eq:
                lab_id = first_eq.laboratory_id
        if lab_id:
            lab_req = LabRequest(
                project_id=project.id,
                requested_by=current_user.id,
                laboratory_id=lab_id,
                status="PENDING_FACULTY",
                usage_duration=payload.expected_usage_duration,
                preferred_dates=payload.preferred_dates,
                purpose=f"Initial prototype equipment request for {project.title}",
            )
            db.add(lab_req)
            db.flush()
            for item in payload.requested_equipment:
                eq = db.query(Equipment).filter(Equipment.id == item.equipment_id).first()
                if not eq:
                    raise HTTPException(status_code=400, detail=f"Equipment ID {item.equipment_id} not found.")
                db.add(
                    EquipmentAllocation(
                        lab_request_id=lab_req.id,
                        project_id=project.id,
                        equipment_id=eq.id,
                        quantity=item.quantity,
                        status="REQUESTED",
                    )
                )

    db.add(
        ProjectStatusHistory(
            project_id=project.id,
            changed_by=current_user.id,
            from_status="",
            to_status=initial_status,
            from_stage="",
            to_stage="SEED",
            note="Project idea submitted to SEEDS portal." if not payload.is_draft else "Saved as draft.",
        )
    )

    if not payload.is_draft:
        cat_res = categorize_project(db, project.title, project.description, project.problem_statement, project.id, current_user)
        project.ai_suggested_category = cat_res.get("suggested_category", "")
        summarize_project(db, project, current_user)

        notify_user(
            db,
            current_user.id,
            title=f"Proposal Submitted: {project.reference_id}",
            message=f"Your project '{project.title}' has been submitted to the faculty review queue.",
            notification_type="PROJECT_SUBMITTED",
            link_url=f"/student/projects/{project.id}",
            email_recipient=(current_user.email, current_user.full_name),
            email_subject="SEEDS Project Submission Successful.",
            email_metadata=[
                ("Student Name", current_user.full_name),
                ("Project Title", project.title),
                ("Reference ID", project.reference_id),
                ("Submission Date", format_utc_date()),
                ("Current Stage", "SEED (Submitted for Review)"),
            ],
        )

        # Notify faculty reviewers
        faculty_users = db.query(User).join(User.role).filter(User.role.has(name="FACULTY"), User.is_active == True).all()
        for fac in faculty_users[:3]:
            notify_user(
                db,
                fac.id,
                title=f"New Proposal in Review Queue: {project.reference_id}",
                message=f"Team '{project.team_name}' submitted '{project.title}' for faculty review.",
                notification_type="REVIEW_QUEUE",
                link_url="/faculty/review-queue",
            )

    record_audit_log(
        db,
        "PROJECT_CREATED",
        "Project",
        project.reference_id,
        f"Created project '{project.title}' ({initial_status})",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()

    created = _project_query(db).filter(Project.id == project.id).first()
    return serialize_project(created)


@router.get("/{project_id}", summary="Get full project details")
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = _project_query(db).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    role_name = current_user.role.name
    if role_name == ROLE_STUDENT and project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Students cannot view another team's private submission.")
    if role_name in PARTNER_ROLES:
        if not project.is_public_discoverable or project.lifecycle_stage not in {"SAPLING", "HARVEST"}:
            raise HTTPException(status_code=403, detail="This project is not cleared for external partner discovery.")

    return serialize_project(project, hide_confidential=(role_name in PARTNER_ROLES))


@router.put("/{project_id}", summary="Edit project proposal (allowed only in DRAFT or MODIFICATION_REQUESTED)")
def update_project(
    project_id: int,
    payload: ProjectUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = _project_query(db).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    role_name = current_user.role.name
    if role_name == ROLE_STUDENT:
        if project.owner_id != current_user.id:
            raise HTTPException(status_code=403, detail="You can only edit your own projects.")
        if project.status not in {"DRAFT", "MODIFICATION_REQUESTED"}:
            raise HTTPException(
                status_code=403,
                detail=f"Proposals cannot be edited in '{project.status}' status. Editing is permitted only for DRAFT or MODIFICATION_REQUESTED.",
            )
    elif role_name not in STAFF_ROLES:
        raise HTTPException(status_code=403, detail="Not permitted to edit project.")

    update_fields = payload.model_dump(exclude_unset=True, exclude={"resubmit"})
    for key, val in update_fields.items():
        setattr(project, key, val)

    if payload.resubmit and project.status in {"DRAFT", "MODIFICATION_REQUESTED"}:
        prev_status = project.status
        project.status = "SUBMITTED"
        db.add(
            ProjectStatusHistory(
                project_id=project.id,
                changed_by=current_user.id,
                from_status=prev_status,
                to_status="SUBMITTED",
                from_stage=project.lifecycle_stage,
                to_stage=project.lifecycle_stage,
                note="Proposal updated and resubmitted for faculty review.",
            )
        )

    record_audit_log(db, "PROJECT_UPDATED", "Project", project.reference_id, "Updated proposal fields", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    return serialize_project(_project_query(db).filter(Project.id == project.id).first())


@router.post("/{project_id}/attachments", summary="Upload proposal PDF, image, or supporting document")
async def upload_attachment(
    project_id: int,
    file_type: str = Form(default="document"),
    is_confidential: bool = Form(default=True),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if current_user.role.name == ROLE_STUDENT and project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot upload files to another team's project.")

    orig_name = Path(file.filename or "upload.bin").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type '{ext}' is not allowed. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB size limit.")

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{project.reference_id}_{secrets.token_hex(8)}{ext}"
    (upload_dir / stored_name).write_bytes(content)

    attachment = ProjectAttachment(
        project_id=project.id,
        uploaded_by=current_user.id,
        file_name=orig_name,
        stored_name=stored_name,
        file_type=file_type,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(content),
        is_confidential=is_confidential,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return {
        "id": attachment.id,
        "file_name": attachment.file_name,
        "file_type": attachment.file_type,
        "file_size_bytes": attachment.file_size_bytes,
    }


@router.get("/{project_id}/attachments/{attachment_id}/download", summary="Download authorized project attachment")
def download_attachment(
    project_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    attachment = (
        db.query(ProjectAttachment)
        .filter(ProjectAttachment.id == attachment_id, ProjectAttachment.project_id == project_id)
        .first()
    )
    if not project or not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found.")

    role_name = current_user.role.name
    if role_name == ROLE_STUDENT and project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to confidential attachment.")
    if role_name in PARTNER_ROLES and (attachment.is_confidential or not project.is_public_discoverable):
        raise HTTPException(status_code=403, detail="Confidential documents are restricted from external partners.")

    file_path = Path(settings.UPLOAD_DIR) / attachment.stored_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk.")
    return FileResponse(path=str(file_path), filename=attachment.file_name, media_type=attachment.mime_type)


@router.post("/{project_id}/review", summary="Faculty/Admin proposal review decision (Approve, Reject, Modify, Comment)")
def review_project(
    project_id: int,
    payload: ProjectReviewActionRequest,
    request: Request,
    current_user: User = Depends(require_roles(APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    project = _project_query(db).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    decision = payload.decision.upper().strip()
    if decision not in {"APPROVED", "REJECTED", "MODIFICATION_REQUESTED", "COMMENT"}:
        raise HTTPException(status_code=400, detail="Invalid review decision.")

    if decision == "REJECTED" and not payload.rejection_reason.strip():
        raise HTTPException(status_code=400, detail="A rejection reason is required when rejecting a proposal.")

    prev_status = project.status
    prev_stage = project.lifecycle_stage

    db.add(
        ProjectReview(
            project_id=project.id,
            reviewer_id=current_user.id,
            decision=decision,
            comments=payload.comments.strip(),
            rejection_reason=payload.rejection_reason.strip(),
        )
    )

    if payload.comments.strip():
        project.faculty_remarks = payload.comments.strip()

    lab_permission_id = None
    if decision == "APPROVED":
        project.status = "APPROVED"
        project.lifecycle_stage = "SPROUT"
        project.completion_percentage = 50
        if not project.approval_reference_id:
            project.approval_reference_id = generate_approval_reference_id(db)
        if payload.mentor_id:
            project.mentor_id = payload.mentor_id
        elif not project.mentor_id:
            project.mentor_id = current_user.id
        if payload.is_public_discoverable is not None:
            project.is_public_discoverable = payload.is_public_discoverable

        # Trigger / Advance lab allocation workflow for pending requests on this project
        for lr in project.lab_requests:
            if lr.status in {"PENDING_FACULTY", "PENDING_LAB_ADMIN"}:
                # Check stock & allocate atomically so single-click "Approve & Grant Lab Access" works seamlessly
                can_allocate = True
                for alloc in lr.allocations:
                    eq = alloc.equipment
                    if not eq or eq.available_stock < alloc.quantity:
                        can_allocate = False
                        break
                if can_allocate and lr.allocations:
                    lr.status = "APPROVED"
                    lr.faculty_reviewer_id = current_user.id
                    lr.lab_admin_reviewer_id = current_user.id
                    lr.scheduled_slot = payload.scheduled_slot or lr.scheduled_slot or "Mon-Fri, 2:00 PM - 5:00 PM"
                    if not lr.permission_id:
                        lr.permission_id = generate_lab_permission_id(db)
                    lab_permission_id = lr.permission_id
                    for alloc in lr.allocations:
                        alloc.equipment.available_stock -= alloc.quantity
                        alloc.equipment.reserved_stock += alloc.quantity
                        alloc.status = "ALLOCATED"
                        alloc.permission_code = lr.permission_id
                        alloc.allocated_by = current_user.id
                else:
                    lr.status = "PENDING_LAB_ADMIN"
                    lr.faculty_reviewer_id = current_user.id

        db.add(
            ProjectStatusHistory(
                project_id=project.id,
                changed_by=current_user.id,
                from_status=prev_status,
                to_status="APPROVED",
                from_stage=prev_stage,
                to_stage="SPROUT",
                note=(
                    f"Approved by {current_user.full_name} ({project.approval_reference_id}). "
                    + (f"Lab Access Permission: {lab_permission_id}" if lab_permission_id else "")
                ).strip(),
            )
        )

        notify_user(
            db,
            project.owner_id,
            title=f"Project Approved & Lab Access Granted ({project.approval_reference_id})",
            message=(
                f"Congratulations! '{project.title}' has been approved by {current_user.full_name} and moved to SPROUT stage."
                + (f" Lab Permission ID: {lab_permission_id}." if lab_permission_id else "")
            ),
            notification_type="PROJECT_APPROVED",
            link_url=f"/student/projects/{project.id}",
            email_recipient=(project.owner.email, project.owner.full_name) if project.owner else None,
            email_subject=f"SEEDS Project Approved - {project.reference_id}",
            email_metadata=[
                ("Project Title", project.title),
                ("Project Reference ID", project.reference_id),
                ("Approval Reference ID", project.approval_reference_id or "-"),
                ("Lab Permission ID", lab_permission_id or "Pending Lab Desk"),
                ("Approved By", current_user.full_name),
                ("Stage", "SPROUT (Lab Approved & Gear Allocated)"),
            ],
        )

    elif decision == "REJECTED":
        project.status = "REJECTED"
        project.rejection_reason = payload.rejection_reason.strip()
        db.add(
            ProjectStatusHistory(
                project_id=project.id,
                changed_by=current_user.id,
                from_status=prev_status,
                to_status="REJECTED",
                from_stage=prev_stage,
                to_stage=prev_stage,
                note=f"Rejected: {payload.rejection_reason.strip()}",
            )
        )
        notify_user(
            db,
            project.owner_id,
            title=f"Proposal Decision Update: {project.reference_id}",
            message=f"Your proposal '{project.title}' was not approved. Reason: {payload.rejection_reason.strip()}",
            notification_type="PROJECT_REJECTED",
            link_url=f"/student/projects/{project.id}",
            email_recipient=(project.owner.email, project.owner.full_name) if project.owner else None,
            email_subject=f"SEEDS Proposal Review Update - {project.reference_id}",
            email_metadata=[
                ("Project Title", project.title),
                ("Reference ID", project.reference_id),
                ("Status", "REJECTED"),
                ("Reason", payload.rejection_reason.strip()),
            ],
        )

    elif decision == "MODIFICATION_REQUESTED":
        project.status = "MODIFICATION_REQUESTED"
        db.add(
            ProjectStatusHistory(
                project_id=project.id,
                changed_by=current_user.id,
                from_status=prev_status,
                to_status="MODIFICATION_REQUESTED",
                from_stage=prev_stage,
                to_stage=prev_stage,
                note=f"Modification requested: {payload.comments.strip()}",
            )
        )
        notify_user(
            db,
            project.owner_id,
            title=f"Modifications Requested: {project.reference_id}",
            message=f"Faculty reviewer requested updates on '{project.title}': {payload.comments.strip()}",
            notification_type="MODIFICATION_REQUESTED",
            link_url=f"/student/projects/{project.id}",
            email_recipient=(project.owner.email, project.owner.full_name) if project.owner else None,
            email_subject=f"SEEDS Modifications Requested - {project.reference_id}",
            email_metadata=[
                ("Project Title", project.title),
                ("Reference ID", project.reference_id),
                ("Reviewer Remarks", payload.comments.strip()),
            ],
        )

    record_audit_log(
        db,
        f"PROJECT_REVIEW_{decision}",
        "Project",
        project.reference_id,
        f"Decision={decision}; Ref={project.approval_reference_id or '-'}; LabPerm={lab_permission_id or '-'}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return serialize_project(_project_query(db).filter(Project.id == project.id).first())


@router.post("/{project_id}/stage", summary="Advance project lifecycle stage or partner visibility")
def update_project_stage(
    project_id: int,
    payload: ProjectStageUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    project = _project_query(db).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    stage = payload.lifecycle_stage.upper().strip()
    if stage not in STAGE_COMPLETION:
        raise HTTPException(status_code=400, detail="Stage must be SEED, SPROUT, SAPLING, or HARVEST.")

    prev_stage = project.lifecycle_stage
    prev_status = project.status
    project.lifecycle_stage = stage
    project.completion_percentage = STAGE_COMPLETION[stage]

    if payload.status:
        project.status = payload.status.upper()
    elif stage == "SAPLING":
        project.status = "PROTOTYPE_READY"
        project.is_public_discoverable = True if payload.is_public_discoverable is None else payload.is_public_discoverable
    elif stage == "HARVEST":
        project.status = "COLLABORATING"
        project.is_public_discoverable = True if payload.is_public_discoverable is None else payload.is_public_discoverable

    if payload.is_public_discoverable is not None:
        project.is_public_discoverable = payload.is_public_discoverable
    if payload.is_featured is not None:
        project.is_featured = payload.is_featured
    if payload.share_contact_with_partners is not None:
        project.share_contact_with_partners = payload.share_contact_with_partners

    db.add(
        ProjectStatusHistory(
            project_id=project.id,
            changed_by=current_user.id,
            from_status=prev_status,
            to_status=project.status,
            from_stage=prev_stage,
            to_stage=stage,
            note=payload.note or f"Lifecycle stage updated to {stage}.",
        )
    )
    notify_user(
        db,
        project.owner_id,
        title=f"Project Stage Updated to {stage}",
        message=f"'{project.title}' ({project.reference_id}) has reached the {stage} stage ({project.completion_percentage}% complete).",
        notification_type="STAGE_UPDATE",
        link_url=f"/student/projects/{project.id}",
    )
    record_audit_log(db, "PROJECT_STAGE_UPDATED", "Project", project.reference_id, f"{prev_stage} -> {stage}", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    return serialize_project(_project_query(db).filter(Project.id == project.id).first())
