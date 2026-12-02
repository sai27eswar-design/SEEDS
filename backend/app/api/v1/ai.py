"""AI-Powered Innovation Assistant API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.labs import EquipmentAllocation, LabRequest
from app.models.projects import Project
from app.models.users import User
from app.schemas.schemas import AIAnalyzePayload
from app.services.ai_service import (
    categorize_project,
    detect_similar_projects,
    improve_proposal,
    recommend_equipment,
    summarize_project,
)

router = APIRouter(prefix="/ai", tags=["AI Innovation Assistant"])
settings = get_settings()


@router.get("/status", summary="Check AI provider status (Gemini vs local fallback)")
def ai_status():
    configured = bool(settings.GEMINI_API_KEY)
    return {
        "gemini_configured": configured,
        "model": settings.GEMINI_MODEL if configured else "local-heuristic-fallback",
        "advisory_disclaimer": "AI assists decision-making only. Human faculty members make all final approval/rejection decisions.",
    }


@router.post("/categorize", summary="Auto-categorize a project proposal")
def ai_categorize(
    payload: AIAnalyzePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = categorize_project(
        db,
        title=payload.title,
        description=payload.description,
        problem_statement=payload.problem_statement,
        project_id=payload.project_id,
        user=current_user,
    )
    db.commit()
    return result


@router.post("/similar", summary="Detect similar existing campus projects")
def ai_similar(
    payload: AIAnalyzePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = detect_similar_projects(
        db,
        title=payload.title,
        description=payload.description,
        problem_statement=payload.problem_statement,
        exclude_project_id=payload.project_id,
        user=current_user,
    )
    db.commit()
    return result


@router.post("/recommend-equipment", summary="Recommend available lab equipment based on requirements")
def ai_recommend_equipment(
    payload: AIAnalyzePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = recommend_equipment(
        db,
        title=payload.title,
        description=payload.description,
        problem_statement=payload.problem_statement,
        proposed_solution=payload.proposed_solution,
        project_id=payload.project_id,
        user=current_user,
    )
    db.commit()
    return result


@router.post("/improve", summary="Get proposal improvement suggestions")
def ai_improve(
    payload: AIAnalyzePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = improve_proposal(
        db,
        title=payload.title,
        problem_statement=payload.problem_statement,
        proposed_solution=payload.proposed_solution,
        expected_impact=payload.expected_impact,
        estimated_budget=payload.estimated_budget,
        project_id=payload.project_id,
        user=current_user,
    )
    db.commit()
    return result


@router.post("/projects/{project_id}/summarize", summary="Generate or refresh Executive AI Brief for a project")
def ai_summarize_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .options(joinedload(Project.lab_requests).joinedload(LabRequest.allocations).joinedload(EquipmentAllocation.equipment))
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    result = summarize_project(db, project, current_user)
    db.commit()
    return result
