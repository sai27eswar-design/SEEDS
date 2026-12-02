"""Shared response serializers for users, projects, labs, and partner objects."""

import json
from typing import Any, Dict
from app.models.labs import Equipment, EquipmentAllocation, LabRequest, Laboratory
from app.models.projects import Project
from app.models.users import User


def serialize_user(user: User) -> Dict[str, Any]:
    profile_details: Dict[str, Any] = {}
    if user.student_profile:
        profile_details = {
            "roll_number": user.student_profile.roll_number,
            "program": user.student_profile.program,
            "year_of_study": user.student_profile.year_of_study,
            "section": user.student_profile.section,
            "skills": user.student_profile.skills,
            "bio": user.student_profile.bio,
        }
    elif user.faculty_profile:
        profile_details = {
            "employee_id": user.faculty_profile.employee_id,
            "designation": user.faculty_profile.designation,
            "specialization": user.faculty_profile.specialization,
            "office_room": user.faculty_profile.office_room,
            "is_available_mentor": user.faculty_profile.is_available_mentor,
        }
    elif user.partner_profile:
        profile_details = {
            "organization_name": user.partner_profile.organization_name,
            "partner_type": user.partner_profile.partner_type,
            "industry_sector": user.partner_profile.industry_sector,
            "website": user.partner_profile.website,
            "registration_number": user.partner_profile.registration_number,
            "location": user.partner_profile.location,
            "focus_areas": user.partner_profile.focus_areas,
        }

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role_name": user.role.name if user.role else "",
        "role_display": user.role.display_name if user.role else "",
        "department_id": user.department_id,
        "department_code": user.department.code if user.department else None,
        "department_name": user.department.name if user.department else None,
        "is_active": user.is_active,
        "approval_status": user.approval_status,
        "is_demo_account": user.is_demo_account,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "profile_details": profile_details,
    }


def serialize_project(project: Project, hide_confidential: bool = False) -> Dict[str, Any]:
    evals = project.evaluations or []
    avg_scores = None
    if evals:
        n = len(evals)
        avg_scores = {
            "count": n,
            "feasibility": round(sum(e.feasibility_score for e in evals) / n, 1),
            "innovation": round(sum(e.innovation_score for e in evals) / n, 1),
            "social_impact": round(sum(e.social_impact_score for e in evals) / n, 1),
            "market_potential": round(sum(e.market_potential_score for e in evals) / n, 1),
            "scalability": round(sum(e.scalability_score for e in evals) / n, 1),
            "overall": round(sum(e.overall_score for e in evals) / n, 1),
        }

    ai_summary_parsed = None
    if project.ai_summary:
        try:
            ai_summary_parsed = json.loads(project.ai_summary)
        except Exception:
            ai_summary_parsed = {"summary": project.ai_summary}

    show_contact = (not hide_confidential) or project.share_contact_with_partners

    return {
        "id": project.id,
        "reference_id": project.reference_id,
        "approval_reference_id": project.approval_reference_id,
        "title": project.title,
        "description": project.description,
        "department_id": project.department_id,
        "department_code": project.department.code if project.department else "",
        "department_name": project.department.name if project.department else "",
        "category_id": project.category_id,
        "category_name": project.category.name if project.category else "",
        "team_name": project.team_name,
        "team_leader_name": project.team_leader_name,
        "contact_email": project.contact_email if show_contact else "Protected (Contact via SEEDS Messaging)",
        "owner_id": project.owner_id,
        "owner_name": project.owner.full_name if project.owner else "",
        "mentor_id": project.mentor_id,
        "mentor_name": project.mentor.full_name if project.mentor else None,
        "problem_statement": project.problem_statement,
        "proposed_solution": project.proposed_solution,
        "technologies_used": project.technologies_used,
        "innovation_description": project.innovation_description,
        "expected_impact": project.expected_impact,
        "project_objectives": project.project_objectives,
        "preferred_lab_id": project.preferred_lab_id,
        "preferred_lab_name": project.preferred_lab.name if project.preferred_lab else None,
        "required_components": project.required_components,
        "expected_usage_duration": project.expected_usage_duration,
        "preferred_dates": project.preferred_dates,
        "additional_requirements": project.additional_requirements,
        "estimated_budget": project.estimated_budget,
        "funding_requirements": project.funding_requirements,
        "lifecycle_stage": project.lifecycle_stage,
        "status": project.status,
        "completion_percentage": project.completion_percentage,
        "is_public_discoverable": project.is_public_discoverable,
        "is_featured": project.is_featured,
        "share_contact_with_partners": project.share_contact_with_partners,
        "is_demo_seed": project.is_demo_seed,
        "ai_summary": ai_summary_parsed,
        "ai_suggested_category": project.ai_suggested_category,
        "thumbnail_url": project.thumbnail_url,
        "rejection_reason": project.rejection_reason,
        "faculty_remarks": project.faculty_remarks,
        "average_evaluation": avg_scores,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
        "members": [
            {
                "id": m.id,
                "name": m.name,
                "roll_number": m.roll_number if show_contact else "Protected",
                "email": m.email if show_contact else "",
                "role_in_team": m.role_in_team,
            }
            for m in (project.members or [])
        ],
        "attachments": [
            {
                "id": a.id,
                "file_name": a.file_name,
                "file_type": a.file_type,
                "mime_type": a.mime_type,
                "file_size_bytes": a.file_size_bytes,
                "is_confidential": a.is_confidential,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in (project.attachments or [])
            if (not hide_confidential or not a.is_confidential)
        ],
        "reviews": [
            {
                "id": r.id,
                "decision": r.decision,
                "comments": r.comments,
                "rejection_reason": r.rejection_reason,
                "reviewer_name": r.reviewer.full_name if r.reviewer else "Faculty",
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in (project.reviews or [])
        ],
        "status_history": [
            {
                "id": h.id,
                "from_status": h.from_status,
                "to_status": h.to_status,
                "from_stage": h.from_stage,
                "to_stage": h.to_stage,
                "note": h.note,
                "changed_by_name": h.actor.full_name if h.actor else "System",
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in (project.status_history or [])
        ],
        "lab_requests": [
            serialize_lab_request(lr) for lr in (project.lab_requests or [])
        ],
        "evaluations": [
            {
                "id": e.id,
                "partner_id": e.partner_id,
                "partner_name": e.partner.full_name if e.partner else "Partner",
                "organization_name": (
                    e.partner.partner_profile.organization_name
                    if (e.partner and e.partner.partner_profile)
                    else "Industry Partner"
                ),
                "feasibility_score": e.feasibility_score,
                "innovation_score": e.innovation_score,
                "social_impact_score": e.social_impact_score,
                "market_potential_score": e.market_potential_score,
                "scalability_score": e.scalability_score,
                "overall_score": e.overall_score,
                "technical_feedback": e.technical_feedback,
                "suggested_improvements": e.suggested_improvements,
                "deployment_interest": e.deployment_interest,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in evals
        ],
    }


def serialize_equipment(eq: Equipment) -> Dict[str, Any]:
    return {
        "id": eq.id,
        "laboratory_id": eq.laboratory_id,
        "laboratory_name": eq.laboratory.name if eq.laboratory else "",
        "laboratory_code": eq.laboratory.code if eq.laboratory else "",
        "name": eq.name,
        "sku": eq.sku,
        "category": eq.category,
        "specifications": eq.specifications,
        "total_quantity": eq.total_quantity,
        "available_stock": eq.available_stock,
        "reserved_stock": eq.reserved_stock,
        "maintenance_status": eq.maintenance_status,
        "updated_at": eq.updated_at.isoformat() if eq.updated_at else None,
    }


def serialize_lab_request(lr: LabRequest) -> Dict[str, Any]:
    return {
        "id": lr.id,
        "permission_id": lr.permission_id,
        "project_id": lr.project_id,
        "project_title": lr.project.title if lr.project else "",
        "project_reference_id": lr.project.reference_id if lr.project else "",
        "requested_by": lr.requested_by,
        "requester_name": lr.requester.full_name if lr.requester else "",
        "laboratory_id": lr.laboratory_id,
        "laboratory_name": lr.laboratory.name if lr.laboratory else "",
        "laboratory_location": lr.laboratory.location if lr.laboratory else "",
        "status": lr.status,
        "usage_duration": lr.usage_duration,
        "preferred_dates": lr.preferred_dates,
        "scheduled_slot": lr.scheduled_slot,
        "purpose": lr.purpose,
        "remarks": lr.remarks,
        "created_at": lr.created_at.isoformat() if lr.created_at else None,
        "allocations": [
            {
                "id": al.id,
                "equipment_id": al.equipment_id,
                "equipment_name": al.equipment.name if al.equipment else "",
                "sku": al.equipment.sku if al.equipment else "",
                "quantity": al.quantity,
                "status": al.status,
                "permission_code": al.permission_code,
                "allocated_at": al.allocated_at.isoformat() if al.allocated_at else None,
                "returned_at": al.returned_at.isoformat() if al.returned_at else None,
            }
            for al in (lr.allocations or [])
        ],
    }
