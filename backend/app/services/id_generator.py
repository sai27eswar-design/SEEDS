"""Reference and permission ID generators for SEEDS projects and lab allocations."""

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.labs import LabRequest
from app.models.projects import Project


def generate_project_reference_id(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"SEEDS-{year}-"
    existing = (
        db.query(Project.reference_id)
        .filter(Project.reference_id.like(f"{prefix}%"))
        .all()
    )
    max_num = 0
    for (ref_id,) in existing:
        try:
            num = int(ref_id.split("-")[-1])
            max_num = max(max_num, num)
        except ValueError:
            continue
    return f"{prefix}{max_num + 1:04d}"


def generate_approval_reference_id(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"SEEDS-APP-{year}-"
    existing = (
        db.query(Project.approval_reference_id)
        .filter(Project.approval_reference_id.isnot(None))
        .filter(Project.approval_reference_id.like(f"{prefix}%"))
        .all()
    )
    max_num = 0
    for (ref_id,) in existing:
        if not ref_id:
            continue
        try:
            num = int(ref_id.split("-")[-1])
            max_num = max(max_num, num)
        except ValueError:
            continue
    return f"{prefix}{max_num + 1:04d}"


def generate_lab_permission_id(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"SEEDS-LAB-{year}-"
    existing = (
        db.query(LabRequest.permission_id)
        .filter(LabRequest.permission_id.isnot(None))
        .filter(LabRequest.permission_id.like(f"{prefix}%"))
        .all()
    )
    max_num = 0
    for (perm_id,) in existing:
        if not perm_id:
            continue
        try:
            num = int(perm_id.split("-")[-1])
            max_num = max(max_num, num)
        except ValueError:
            continue
    return f"{prefix}{max_num + 1:04d}"
