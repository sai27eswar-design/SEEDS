"""Laboratory resource management, equipment inventory CRUD, allocation workflow, and returns."""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.api.v1.serializers import serialize_equipment, serialize_lab_request
from app.core.database import get_db
from app.core.deps import (
    LAB_APPROVAL_ROLES,
    ROLE_STUDENT,
    STAFF_ROLES,
    get_client_ip,
    get_current_user,
    require_roles,
)
from app.models.labs import Equipment, EquipmentAllocation, LabRequest, Laboratory
from app.models.projects import Project, ProjectStatusHistory
from app.models.users import User
from app.schemas.schemas import (
    EquipmentCreateRequest,
    EquipmentUpdateRequest,
    LabRequestCreate,
    LabRequestDecision,
)
from app.services.audit import record_audit_log
from app.services.id_generator import generate_lab_permission_id
from app.services.notifications import notify_user

router = APIRouter(prefix="/labs", tags=["Laboratories & Equipment"])


@router.get("", summary="List campus laboratories")
def list_laboratories(db: Session = Depends(get_db)):
    labs = (
        db.query(Laboratory)
        .options(joinedload(Laboratory.department), joinedload(Laboratory.lab_admin), joinedload(Laboratory.equipment_items))
        .order_by(Laboratory.name)
        .all()
    )
    return [
        {
            "id": lab.id,
            "name": lab.name,
            "code": lab.code,
            "department_id": lab.department_id,
            "department_code": lab.department.code if lab.department else "",
            "location": lab.location,
            "lab_admin_name": lab.lab_admin.full_name if lab.lab_admin else "Lab Administrator",
            "capacity": lab.capacity,
            "description": lab.description,
            "equipment_count": len(lab.equipment_items),
            "total_units": sum(e.total_quantity for e in lab.equipment_items),
            "available_units": sum(e.available_stock for e in lab.equipment_items),
        }
        for lab in labs
    ]


@router.get("/equipment", summary="List laboratory equipment inventory")
def list_equipment(
    laboratory_id: Optional[int] = None,
    search: str = "",
    maintenance_status: str = "",
    db: Session = Depends(get_db),
):
    q = db.query(Equipment).options(joinedload(Equipment.laboratory))
    if laboratory_id:
        q = q.filter(Equipment.laboratory_id == laboratory_id)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(Equipment.name.ilike(term) | Equipment.sku.ilike(term) | Equipment.category.ilike(term))
    if maintenance_status:
        q = q.filter(Equipment.maintenance_status == maintenance_status.upper())
    items = q.order_by(Equipment.laboratory_id, Equipment.name).all()
    return [serialize_equipment(eq) for eq in items]


@router.post("/equipment", status_code=status.HTTP_201_CREATED, summary="Register new lab equipment")
def create_equipment(
    payload: EquipmentCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles(LAB_APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    if not db.query(Laboratory).filter(Laboratory.id == payload.laboratory_id).first():
        raise HTTPException(status_code=400, detail="Laboratory not found.")
    if db.query(Equipment).filter(Equipment.sku == payload.sku.strip()).first():
        raise HTTPException(status_code=400, detail="An equipment item with this SKU already exists.")

    avail = payload.available_stock if payload.available_stock is not None else payload.total_quantity
    if avail > payload.total_quantity:
        raise HTTPException(status_code=400, detail="Available stock cannot exceed total quantity.")

    eq = Equipment(
        laboratory_id=payload.laboratory_id,
        name=payload.name.strip(),
        sku=payload.sku.strip(),
        category=payload.category.strip(),
        specifications=payload.specifications.strip(),
        total_quantity=payload.total_quantity,
        available_stock=avail,
        reserved_stock=payload.total_quantity - avail,
        maintenance_status=payload.maintenance_status.upper(),
    )
    db.add(eq)
    record_audit_log(db, "EQUIPMENT_CREATED", "Equipment", eq.sku, f"Added {eq.name} (qty={eq.total_quantity})", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    eq = db.query(Equipment).options(joinedload(Equipment.laboratory)).filter(Equipment.id == eq.id).first()
    return serialize_equipment(eq)


@router.put("/equipment/{equipment_id}", summary="Edit equipment stock or maintenance status")
def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(LAB_APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    eq = db.query(Equipment).options(joinedload(Equipment.laboratory)).filter(Equipment.id == equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found.")

    if payload.name is not None:
        eq.name = payload.name.strip()
    if payload.category is not None:
        eq.category = payload.category.strip()
    if payload.specifications is not None:
        eq.specifications = payload.specifications.strip()
    if payload.maintenance_status is not None:
        eq.maintenance_status = payload.maintenance_status.upper()

    if payload.total_quantity is not None:
        if payload.total_quantity < eq.reserved_stock:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot reduce total quantity below currently reserved stock ({eq.reserved_stock}).",
            )
        delta = payload.total_quantity - eq.total_quantity
        eq.total_quantity = payload.total_quantity
        eq.available_stock = max(0, eq.available_stock + delta)

    if payload.available_stock is not None:
        if payload.available_stock + eq.reserved_stock > eq.total_quantity:
            raise HTTPException(status_code=400, detail="Available + reserved stock cannot exceed total quantity.")
        eq.available_stock = payload.available_stock

    record_audit_log(db, "EQUIPMENT_UPDATED", "Equipment", eq.sku, f"Updated {eq.name} (avail={eq.available_stock}/{eq.total_quantity}, status={eq.maintenance_status})", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    db.refresh(eq)
    return serialize_equipment(eq)


@router.get("/requests", summary="List lab allocation requests")
def list_lab_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(LabRequest).options(
        joinedload(LabRequest.project),
        joinedload(LabRequest.laboratory),
        joinedload(LabRequest.requester),
        joinedload(LabRequest.allocations).joinedload(EquipmentAllocation.equipment),
    )
    if current_user.role.name == ROLE_STUDENT:
        q = q.filter(LabRequest.requested_by == current_user.id)
    elif current_user.role.name not in STAFF_ROLES:
        raise HTTPException(status_code=403, detail="Unauthorized to view lab requests.")

    items = q.order_by(LabRequest.created_at.desc()).all()
    return [serialize_lab_request(lr) for lr in items]


@router.post("/requests", status_code=status.HTTP_201_CREATED, summary="Submit a laboratory & equipment request")
def create_lab_request(
    payload: LabRequestCreate,
    request: Request,
    current_user: User = Depends(require_roles([ROLE_STUDENT, *STAFF_ROLES])),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    if current_user.role.name == ROLE_STUDENT and project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only request lab access for your own project.")
    if not db.query(Laboratory).filter(Laboratory.id == payload.laboratory_id).first():
        raise HTTPException(status_code=404, detail="Laboratory not found.")

    lr = LabRequest(
        project_id=project.id,
        requested_by=current_user.id,
        laboratory_id=payload.laboratory_id,
        status="PENDING_FACULTY",
        usage_duration=payload.usage_duration,
        preferred_dates=payload.preferred_dates,
        purpose=payload.purpose or f"Lab access for {project.title}",
    )
    db.add(lr)
    db.flush()

    for item in payload.items:
        eq = db.query(Equipment).filter(Equipment.id == item.equipment_id).first()
        if not eq:
            raise HTTPException(status_code=404, detail=f"Equipment ID {item.equipment_id} not found.")
        if eq.maintenance_status != "OPERATIONAL":
            raise HTTPException(status_code=400, detail=f"'{eq.name}' is currently '{eq.maintenance_status}' and unavailable.")
        if item.quantity > eq.available_stock:
            raise HTTPException(
                status_code=400,
                detail=f"Requested quantity ({item.quantity}) exceeds available stock ({eq.available_stock}) for '{eq.name}'.",
            )
        db.add(
            EquipmentAllocation(
                lab_request_id=lr.id,
                project_id=project.id,
                equipment_id=eq.id,
                quantity=item.quantity,
                status="REQUESTED",
            )
        )

    record_audit_log(db, "LAB_REQUEST_CREATED", "LabRequest", lr.id, f"Project {project.reference_id} requested lab resources", actor=current_user, ip_address=get_client_ip(request))
    db.commit()
    lr = (
        db.query(LabRequest)
        .options(
            joinedload(LabRequest.project),
            joinedload(LabRequest.laboratory),
            joinedload(LabRequest.requester),
            joinedload(LabRequest.allocations).joinedload(EquipmentAllocation.equipment),
        )
        .filter(LabRequest.id == lr.id)
        .first()
    )
    return serialize_lab_request(lr)


@router.post("/requests/{request_id}/decision", summary="Approve or reject a lab allocation request")
def decide_lab_request(
    request_id: int,
    payload: LabRequestDecision,
    request: Request,
    current_user: User = Depends(require_roles(LAB_APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    lr = (
        db.query(LabRequest)
        .options(
            joinedload(LabRequest.project),
            joinedload(LabRequest.laboratory),
            joinedload(LabRequest.requester),
            joinedload(LabRequest.allocations).joinedload(EquipmentAllocation.equipment),
        )
        .filter(LabRequest.id == request_id)
        .first()
    )
    if not lr:
        raise HTTPException(status_code=404, detail="Lab request not found.")

    action = payload.action.upper().strip()
    if action == "FACULTY_APPROVE":
        lr.status = "PENDING_LAB_ADMIN"
        lr.faculty_reviewer_id = current_user.id
        lr.remarks = payload.remarks
        record_audit_log(db, "LAB_REQUEST_FACULTY_ENDORSED", "LabRequest", lr.id, "Forwarded to Lab Admin", actor=current_user, ip_address=get_client_ip(request))
        db.commit()
        return serialize_lab_request(lr)

    if action == "LAB_APPROVE":
        if lr.status == "APPROVED":
            raise HTTPException(status_code=400, detail="Lab request is already approved.")
        # Verify stock atomically before deducting
        for alloc in lr.allocations:
            eq = alloc.equipment
            if not eq or eq.maintenance_status != "OPERATIONAL":
                raise HTTPException(status_code=400, detail=f"Equipment '{eq.name if eq else alloc.equipment_id}' is not operational.")
            if alloc.quantity > eq.available_stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for '{eq.name}': requested {alloc.quantity}, available {eq.available_stock}.",
                )

        perm_id = lr.permission_id or generate_lab_permission_id(db)
        lr.permission_id = perm_id
        lr.status = "APPROVED"
        lr.lab_admin_reviewer_id = current_user.id
        lr.scheduled_slot = payload.scheduled_slot
        lr.remarks = payload.remarks

        now = datetime.now(timezone.utc)
        for alloc in lr.allocations:
            alloc.equipment.available_stock -= alloc.quantity
            alloc.equipment.reserved_stock += alloc.quantity
            alloc.status = "ALLOCATED"
            alloc.permission_code = perm_id
            alloc.allocated_by = current_user.id
            alloc.allocated_at = now

        if lr.project and lr.project.lifecycle_stage == "SEED":
            lr.project.lifecycle_stage = "SPROUT"
            lr.project.status = "APPROVED"
            lr.project.completion_percentage = 50
            db.add(
                ProjectStatusHistory(
                    project_id=lr.project.id,
                    changed_by=current_user.id,
                    from_status="SUBMITTED",
                    to_status="APPROVED",
                    from_stage="SEED",
                    to_stage="SPROUT",
                    note=f"Lab access granted ({perm_id}) and equipment allocated.",
                )
            )

        notify_user(
            db,
            lr.requested_by,
            title=f"Lab Access Approved: {perm_id}",
            message=f"Your lab request for '{lr.project.title if lr.project else 'Project'}' in {lr.laboratory.name} is approved. Slot: {lr.scheduled_slot}.",
            notification_type="LAB_ALLOCATED",
            link_url="/student/lab-requests",
            email_recipient=(lr.requester.email, lr.requester.full_name) if lr.requester else None,
            email_subject=f"SEEDS Lab Permission Granted - {perm_id}",
            email_metadata=[
                ("Permission ID", perm_id),
                ("Laboratory", lr.laboratory.name),
                ("Scheduled Slot", lr.scheduled_slot),
                ("Approved By", current_user.full_name),
            ],
        )
        record_audit_log(db, "LAB_ACCESS_GRANTED", "LabRequest", perm_id, f"Allocated {len(lr.allocations)} items for project {lr.project.reference_id if lr.project else lr.project_id}", actor=current_user, ip_address=get_client_ip(request))
        db.commit()
        return serialize_lab_request(lr)

    if action == "REJECT":
        lr.status = "REJECTED"
        lr.remarks = payload.remarks or "Request declined by lab staff."
        for alloc in lr.allocations:
            alloc.status = "CANCELLED"
        notify_user(
            db,
            lr.requested_by,
            title="Lab Request Declined",
            message=f"Lab request for '{lr.project.title if lr.project else ''}' was declined. Remarks: {lr.remarks}",
            notification_type="LAB_REJECTED",
            link_url="/student/lab-requests",
        )
        record_audit_log(db, "LAB_REQUEST_REJECTED", "LabRequest", lr.id, lr.remarks, actor=current_user, ip_address=get_client_ip(request))
        db.commit()
        return serialize_lab_request(lr)

    raise HTTPException(status_code=400, detail="Action must be FACULTY_APPROVE, LAB_APPROVE, or REJECT.")


@router.post("/allocations/{allocation_id}/return", summary="Mark allocated equipment as returned and restore stock")
def return_equipment(
    allocation_id: int,
    request: Request,
    current_user: User = Depends(require_roles(LAB_APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    alloc = (
        db.query(EquipmentAllocation)
        .options(joinedload(EquipmentAllocation.equipment), joinedload(EquipmentAllocation.lab_request))
        .filter(EquipmentAllocation.id == allocation_id)
        .first()
    )
    if not alloc:
        raise HTTPException(status_code=404, detail="Allocation not found.")
    if alloc.status != "ALLOCATED" and alloc.status != "RESERVED":
        raise HTTPException(status_code=400, detail=f"Allocation is currently '{alloc.status}' and cannot be returned.")

    alloc.status = "RETURNED"
    alloc.returned_at = datetime.now(timezone.utc)
    if alloc.equipment:
        alloc.equipment.available_stock = min(alloc.equipment.total_quantity, alloc.equipment.available_stock + alloc.quantity)
        alloc.equipment.reserved_stock = max(0, alloc.equipment.reserved_stock - alloc.quantity)

    record_audit_log(
        db,
        "EQUIPMENT_RETURNED",
        "EquipmentAllocation",
        alloc.id,
        f"Returned {alloc.quantity}x {alloc.equipment.name if alloc.equipment else alloc.equipment_id}",
        actor=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Equipment returned and stock restored.", "allocation_id": alloc.id}


@router.get("/allocations", summary="View equipment allocation history")
def list_allocations(
    current_user: User = Depends(require_roles(STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    items = (
        db.query(EquipmentAllocation)
        .options(joinedload(EquipmentAllocation.equipment), joinedload(EquipmentAllocation.project), joinedload(EquipmentAllocation.lab_request))
        .order_by(EquipmentAllocation.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": a.id,
            "permission_code": a.permission_code,
            "project_id": a.project_id,
            "project_reference_id": a.project.reference_id if a.project else "",
            "project_title": a.project.title if a.project else "",
            "equipment_id": a.equipment_id,
            "equipment_name": a.equipment.name if a.equipment else "",
            "quantity": a.quantity,
            "status": a.status,
            "allocated_at": a.allocated_at.isoformat() if a.allocated_at else None,
            "returned_at": a.returned_at.isoformat() if a.returned_at else None,
        }
        for a in items
    ]
