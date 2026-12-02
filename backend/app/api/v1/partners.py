"""MSME & NGO Partner Portal endpoints: evaluations, saved projects, collaborations, mentorship, and messaging."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.v1.serializers import serialize_project
from app.core.database import get_db
from app.core.deps import (
    PARTNER_ROLES,
    ROLE_STUDENT,
    STAFF_ROLES,
    get_client_ip,
    get_current_user,
    require_roles,
)
from app.models.partners import (
    CollaborationRequest,
    MentorshipRequest,
    Message,
    PartnerEvaluation,
    SavedProject,
)
from app.models.projects import Project, ProjectStatusHistory
from app.models.users import User
from app.schemas.schemas import (
    CollaborationRequestCreate,
    CollaborationStatusUpdate,
    MentorshipRequestCreate,
    MessageCreate,
    PartnerEvaluationCreate,
)
from app.services.audit import record_audit_log
from app.services.notifications import notify_user

router = APIRouter(prefix="/partners", tags=["MSME & NGO Partners"])


@router.get("/saved", summary="List partner's saved projects")
def list_saved_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved = db.query(SavedProject).filter(SavedProject.user_id == current_user.id).all()
    project_ids = [s.project_id for s in saved]
    if not project_ids:
        return []
    projects = (
        db.query(Project)
        .options(joinedload(Project.category), joinedload(Project.department), joinedload(Project.evaluations))
        .filter(Project.id.in_(project_ids), Project.is_public_discoverable == True)
        .all()
    )
    return [serialize_project(p, hide_confidential=True) for p in projects]


@router.post("/saved/{project_id}", summary="Toggle save/bookmark on a discoverable project")
def toggle_saved_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id, Project.is_public_discoverable == True).first()
    if not project:
        raise HTTPException(status_code=404, detail="Discoverable project not found.")

    existing = db.query(SavedProject).filter(SavedProject.user_id == current_user.id, SavedProject.project_id == project_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return {"saved": False, "project_id": project_id}
    db.add(SavedProject(user_id=current_user.id, project_id=project_id))
    db.commit()
    return {"saved": True, "project_id": project_id}


@router.get("/evaluations", summary="List partner evaluations")
def list_evaluations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(PartnerEvaluation).options(
        joinedload(PartnerEvaluation.project),
        joinedload(PartnerEvaluation.partner).joinedload(User.partner_profile),
    )
    if current_user.role.name in PARTNER_ROLES:
        q = q.filter(PartnerEvaluation.partner_id == current_user.id)
    elif current_user.role.name == ROLE_STUDENT:
        q = q.join(PartnerEvaluation.project).filter(Project.owner_id == current_user.id)
    evals = q.order_by(PartnerEvaluation.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "project_id": e.project_id,
            "project_title": e.project.title if e.project else "",
            "project_reference_id": e.project.reference_id if e.project else "",
            "partner_name": e.partner.full_name if e.partner else "",
            "organization_name": e.partner.partner_profile.organization_name if (e.partner and e.partner.partner_profile) else "Partner",
            "feasibility_score": e.feasibility_score,
            "innovation_score": e.innovation_score,
            "social_impact_score": e.social_impact_score,
            "market_potential_score": e.market_potential_score,
            "scalability_score": e.scalability_score,
            "overall_score": e.overall_score,
            "technical_feedback": e.technical_feedback,
            "suggested_improvements": e.suggested_improvements,
            "deployment_interest": e.deployment_interest,
            "created_at": e.created_at.isoformat(),
        }
        for e in evals
    ]


@router.post("/projects/{project_id}/evaluate", status_code=status.HTTP_201_CREATED, summary="Submit partner evaluation for a prototype")
def evaluate_project(
    project_id: int,
    payload: PartnerEvaluationCreate,
    request: Request,
    current_user: User = Depends(require_roles([*PARTNER_ROLES, *STAFF_ROLES])),
    db: Session = Depends(get_db),
):
    project = db.query(Project).options(joinedload(Project.owner)).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if current_user.role.name in PARTNER_ROLES and (not project.is_public_discoverable or project.lifecycle_stage not in {"SAPLING", "HARVEST"}):
        raise HTTPException(status_code=403, detail="Only approved prototype-ready projects can be evaluated by partners.")

    overall = round(
        (
            payload.feasibility_score
            + payload.innovation_score
            + payload.social_impact_score
            + payload.market_potential_score
            + payload.scalability_score
        )
        / 5.0,
        2,
    )

    evaluation = PartnerEvaluation(
        project_id=project.id,
        partner_id=current_user.id,
        feasibility_score=payload.feasibility_score,
        innovation_score=payload.innovation_score,
        social_impact_score=payload.social_impact_score,
        market_potential_score=payload.market_potential_score,
        scalability_score=payload.scalability_score,
        overall_score=overall,
        technical_feedback=payload.technical_feedback.strip(),
        suggested_improvements=payload.suggested_improvements.strip(),
        deployment_interest=payload.deployment_interest,
    )
    db.add(evaluation)

    notify_user(
        db,
        project.owner_id,
        title=f"New Partner Evaluation ({overall}/10): {project.reference_id}",
        message=f"{current_user.full_name} evaluated '{project.title}' with an overall score of {overall}/10.",
        notification_type="PARTNER_EVALUATION",
        link_url=f"/student/projects/{project.id}",
    )
    record_audit_log(db, "PARTNER_EVALUATION_SUBMITTED", "Project", project.reference_id, f"Overall score {overall}/10", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    db.refresh(evaluation)
    return {
        "id": evaluation.id,
        "project_id": project.id,
        "overall_score": evaluation.overall_score,
        "message": "Evaluation recorded successfully.",
    }


@router.get("/collaborations", summary="List collaboration requests")
def list_collaborations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CollaborationRequest).options(
        joinedload(CollaborationRequest.project),
        joinedload(CollaborationRequest.partner).joinedload(User.partner_profile),
    )
    role_name = current_user.role.name
    if role_name in PARTNER_ROLES:
        q = q.filter(CollaborationRequest.partner_id == current_user.id)
    elif role_name == ROLE_STUDENT:
        q = q.join(CollaborationRequest.project).filter(Project.owner_id == current_user.id)

    items = q.order_by(CollaborationRequest.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "project_id": c.project_id,
            "project_title": c.project.title if c.project else "",
            "project_reference_id": c.project.reference_id if c.project else "",
            "partner_id": c.partner_id,
            "partner_name": c.partner.full_name if c.partner else "",
            "organization_name": c.partner.partner_profile.organization_name if (c.partner and c.partner.partner_profile) else "Partner Organization",
            "partner_type": c.partner.partner_profile.partner_type if (c.partner and c.partner.partner_profile) else "MSME",
            "collaboration_type": c.collaboration_type,
            "proposal_message": c.proposal_message,
            "proposed_support": c.proposed_support,
            "status": c.status,
            "response_note": c.response_note,
            "created_at": c.created_at.isoformat(),
        }
        for c in items
    ]


@router.post("/collaborations", status_code=status.HTTP_201_CREATED, summary="Create a partner collaboration request")
def create_collaboration_request(
    payload: CollaborationRequestCreate,
    request: Request,
    current_user: User = Depends(require_roles([*PARTNER_ROLES, *STAFF_ROLES])),
    db: Session = Depends(get_db),
):
    project = db.query(Project).options(joinedload(Project.owner)).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if current_user.role.name in PARTNER_ROLES and (not project.is_public_discoverable or project.lifecycle_stage not in {"SAPLING", "HARVEST"}):
        raise HTTPException(status_code=403, detail="Collaboration requests are available only for approved public prototypes.")

    collab = CollaborationRequest(
        project_id=project.id,
        partner_id=current_user.id,
        collaboration_type=payload.collaboration_type.strip(),
        proposal_message=payload.proposal_message.strip(),
        proposed_support=payload.proposed_support.strip(),
        status="PENDING",
    )
    db.add(collab)

    if project.lifecycle_stage == "SAPLING":
        project.lifecycle_stage = "HARVEST"
        project.status = "COLLABORATING"
        project.completion_percentage = 100
        db.add(
            ProjectStatusHistory(
                project_id=project.id,
                changed_by=current_user.id,
                from_status="PROTOTYPE_READY",
                to_status="COLLABORATING",
                from_stage="SAPLING",
                to_stage="HARVEST",
                note=f"Industry collaboration initiated ({payload.collaboration_type}) by {current_user.full_name}.",
            )
        )

    org_name = current_user.partner_profile.organization_name if current_user.partner_profile else current_user.full_name
    notify_user(
        db,
        project.owner_id,
        title=f"Collaboration Interest from {org_name}",
        message=f"{org_name} submitted a '{payload.collaboration_type}' request for '{project.title}'.",
        notification_type="COLLABORATION_REQUEST",
        link_url=f"/student/projects/{project.id}",
        email_recipient=(project.owner.email, project.owner.full_name) if project.owner else None,
        email_subject=f"SEEDS Industry Collaboration Request - {project.reference_id}",
        email_metadata=[
            ("Partner Organization", org_name),
            ("Collaboration Type", payload.collaboration_type),
            ("Project", project.title),
        ],
    )
    record_audit_log(db, "COLLABORATION_REQUESTED", "CollaborationRequest", project.reference_id, f"{org_name}: {payload.collaboration_type}", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    db.refresh(collab)
    return {"id": collab.id, "status": collab.status, "message": "Collaboration request submitted successfully."}


@router.put("/collaborations/{collab_id}", summary="Respond to a collaboration request")
def update_collaboration_status(
    collab_id: int,
    payload: CollaborationStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    collab = db.query(CollaborationRequest).options(joinedload(CollaborationRequest.project)).filter(CollaborationRequest.id == collab_id).first()
    if not collab:
        raise HTTPException(status_code=404, detail="Collaboration request not found.")
    if current_user.role.name == ROLE_STUDENT and collab.project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized.")

    collab.status = payload.status.upper()
    collab.response_note = payload.response_note.strip()
    notify_user(
        db,
        collab.partner_id,
        title=f"Collaboration Request {collab.status}",
        message=f"Update on '{collab.project.title if collab.project else ''}': {collab.response_note or collab.status}",
        notification_type="COLLABORATION_UPDATE",
        link_url="/partner/collaborations",
    )
    db.commit()
    return {"id": collab.id, "status": collab.status}


@router.get("/mentorship", summary="List mentorship requests")
def list_mentorship_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(MentorshipRequest).options(
        joinedload(MentorshipRequest.project),
        joinedload(MentorshipRequest.requester),
        joinedload(MentorshipRequest.mentor),
    )
    if current_user.role.name == ROLE_STUDENT:
        q = q.filter(MentorshipRequest.requested_by == current_user.id)
    elif current_user.role.name in PARTNER_ROLES:
        q = q.filter(or_(MentorshipRequest.requested_by == current_user.id, MentorshipRequest.mentor_id == current_user.id))

    items = q.order_by(MentorshipRequest.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "project_id": m.project_id,
            "project_title": m.project.title if m.project else "",
            "project_reference_id": m.project.reference_id if m.project else "",
            "requester_name": m.requester.full_name if m.requester else "",
            "mentor_id": m.mentor_id,
            "mentor_name": m.mentor.full_name if m.mentor else "",
            "topic": m.topic,
            "message": m.message,
            "status": m.status,
            "mentor_notes": m.mentor_notes,
            "created_at": m.created_at.isoformat(),
        }
        for m in items
    ]


@router.post("/mentorship", status_code=status.HTTP_201_CREATED, summary="Request mentorship (student -> faculty or partner -> team)")
def create_mentorship_request(
    payload: MentorshipRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    mentor_id = payload.mentor_id or project.mentor_id
    if not mentor_id:
        if current_user.role.name in PARTNER_ROLES:
            mentor_id = current_user.id
        else:
            default_fac = db.query(User).join(User.role).filter(User.role.has(name="FACULTY")).first()
            mentor_id = default_fac.id if default_fac else current_user.id

    mr = MentorshipRequest(
        project_id=project.id,
        requested_by=current_user.id,
        mentor_id=mentor_id,
        topic=payload.topic.strip(),
        message=payload.message.strip(),
        status="PENDING",
    )
    db.add(mr)
    notify_user(
        db,
        project.owner_id if current_user.id != project.owner_id else mentor_id,
        title=f"New Mentorship Request: {project.reference_id}",
        message=f"{current_user.full_name} initiated mentorship on '{payload.topic}' for '{project.title}'.",
        notification_type="MENTORSHIP",
        link_url="/student/mentor-connect",
    )
    db.commit()
    db.refresh(mr)
    return {"id": mr.id, "status": mr.status, "message": "Mentorship request created."}


@router.get("/messages", summary="List internal SEEDS messages")
def list_messages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msgs = (
        db.query(Message)
        .options(joinedload(Message.sender), joinedload(Message.recipient), joinedload(Message.project))
        .filter(or_(Message.sender_id == current_user.id, Message.recipient_id == current_user.id))
        .order_by(Message.created_at.desc())
        .all()
    )
    return [
        {
            "id": m.id,
            "project_id": m.project_id,
            "project_title": m.project.title if m.project else None,
            "sender_id": m.sender_id,
            "sender_name": m.sender.full_name if m.sender else "",
            "recipient_id": m.recipient_id,
            "recipient_name": m.recipient.full_name if m.recipient else "",
            "subject": m.subject,
            "body": m.body,
            "is_read": m.is_read,
            "created_at": m.created_at.isoformat(),
        }
        for m in msgs
    ]


@router.post("/messages", status_code=status.HTTP_201_CREATED, summary="Send internal message without exposing private contact details")
def send_message(
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipient = db.query(User).filter(User.id == payload.recipient_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient user not found.")

    msg = Message(
        project_id=payload.project_id,
        sender_id=current_user.id,
        recipient_id=recipient.id,
        subject=payload.subject.strip(),
        body=payload.body.strip(),
    )
    db.add(msg)
    notify_user(
        db,
        recipient.id,
        title=f"New Message from {current_user.full_name}",
        message=payload.subject.strip(),
        notification_type="MESSAGE",
        link_url="/partner/messages" if recipient.role and recipient.role.name in PARTNER_ROLES else "/student/mentor-connect",
    )
    db.commit()
    db.refresh(msg)
    return {"id": msg.id, "message": "Message sent successfully."}
