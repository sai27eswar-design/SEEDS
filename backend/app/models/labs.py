"""SQLAlchemy ORM models for laboratories, equipment inventory, lab requests, and allocations."""

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Laboratory(Base):
    __tablename__ = "laboratories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(150), nullable=False)
    lab_admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    capacity: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    department = relationship("Department")
    lab_admin = relationship("User")
    equipment_items: Mapped[list["Equipment"]] = relationship("Equipment", back_populates="laboratory", cascade="all, delete-orphan")


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    laboratory_id: Mapped[int] = mapped_column(ForeignKey("laboratories.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="Electronics & IoT", nullable=False)
    specifications: Mapped[str] = mapped_column(Text, default="", nullable=False)
    total_quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    available_stock: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    reserved_stock: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    maintenance_status: Mapped[str] = mapped_column(String(40), default="OPERATIONAL", nullable=False)  # OPERATIONAL, MAINTENANCE, RETIRED
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="equipment_items")


class LabRequest(Base):
    __tablename__ = "lab_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    permission_id: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    laboratory_id: Mapped[int] = mapped_column(ForeignKey("laboratories.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="PENDING_FACULTY", nullable=False, index=True)
    # PENDING_FACULTY -> PENDING_LAB_ADMIN -> APPROVED -> COMPLETED / REJECTED
    usage_duration: Mapped[str] = mapped_column(String(100), default="4 Weeks", nullable=False)
    preferred_dates: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    scheduled_slot: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    purpose: Mapped[str] = mapped_column(Text, default="", nullable=False)
    faculty_reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    lab_admin_reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    remarks: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    project = relationship("Project", back_populates="lab_requests")
    laboratory = relationship("Laboratory")
    requester = relationship("User", foreign_keys=[requested_by])
    allocations: Mapped[list["EquipmentAllocation"]] = relationship("EquipmentAllocation", back_populates="lab_request", cascade="all, delete-orphan")


class EquipmentAllocation(Base):
    __tablename__ = "equipment_allocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_request_id: Mapped[int] = mapped_column(ForeignKey("lab_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False, index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="RESERVED", nullable=False, index=True)  # REQUESTED, RESERVED, ALLOCATED, RETURNED, CANCELLED
    permission_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    allocated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    allocated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    due_return_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lab_request: Mapped["LabRequest"] = relationship("LabRequest", back_populates="allocations")
    equipment: Mapped["Equipment"] = relationship("Equipment")
    project = relationship("Project")
