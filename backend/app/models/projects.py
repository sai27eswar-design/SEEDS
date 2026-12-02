"""SQLAlchemy ORM models for projects, categories, members, attachments, reviews, and status history."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ProjectCategory(Base):
    __tablename__ = "project_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reference_id: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    approval_reference_id: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True, index=True)

    # Step 1: Basic Information
    title: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False, index=True)
    team_name: Mapped[str] = mapped_column(String(120), nullable=False)
    team_leader_name: Mapped[str] = mapped_column(String(120), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    mentor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)

    # Step 2: Innovation Details
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_solution: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("project_categories.id"), nullable=False, index=True)
    technologies_used: Mapped[str] = mapped_column(Text, default="", nullable=False)
    innovation_description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expected_impact: Mapped[str] = mapped_column(Text, default="", nullable=False)
    project_objectives: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # Step 3: Lab Requirements summary
    preferred_lab_id: Mapped[int | None] = mapped_column(ForeignKey("laboratories.id"), nullable=True)
    required_components: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expected_usage_duration: Mapped[str] = mapped_column(String(100), default="4 Weeks", nullable=False)
    preferred_dates: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    additional_requirements: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # Step 4: Budget
    estimated_budget: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    funding_requirements: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # Lifecycle & Visibility
    lifecycle_stage: Mapped[str] = mapped_column(String(20), default="SEED", nullable=False, index=True)  # SEED, SPROUT, SAPLING, HARVEST
    status: Mapped[str] = mapped_column(String(40), default="SUBMITTED", nullable=False, index=True)
    completion_percentage: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    is_public_discoverable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    share_contact_with_partners: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Cached AI Fields
    ai_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    ai_suggested_category: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    thumbnail_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    rejection_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    faculty_remarks: Mapped[str] = mapped_column(Text, default="", nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    department = relationship("Department")
    category = relationship("ProjectCategory")
    owner = relationship("User", foreign_keys=[owner_id])
    mentor = relationship("User", foreign_keys=[mentor_id])
    preferred_lab = relationship("Laboratory")
    members: Mapped[list["ProjectMember"]] = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
    attachments: Mapped[list["ProjectAttachment"]] = relationship("ProjectAttachment", back_populates="project", cascade="all, delete-orphan")
    reviews: Mapped[list["ProjectReview"]] = relationship("ProjectReview", back_populates="project", cascade="all, delete-orphan", order_by="ProjectReview.created_at.desc()")
    status_history: Mapped[list["ProjectStatusHistory"]] = relationship("ProjectStatusHistory", back_populates="project", cascade="all, delete-orphan", order_by="ProjectStatusHistory.created_at.desc()")
    lab_requests: Mapped[list["LabRequest"]] = relationship("LabRequest", back_populates="project", cascade="all, delete-orphan")
    evaluations: Mapped[list["PartnerEvaluation"]] = relationship("PartnerEvaluation", back_populates="project", cascade="all, delete-orphan")


class ProjectMember(Base):
    __tablename__ = "project_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    roll_number: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    role_in_team: Mapped[str] = mapped_column(String(80), default="Member", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="members")


class ProjectAttachment(Base):
    __tablename__ = "project_attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(40), default="document", nullable=False)  # proposal_pdf, image, supporting_doc
    mime_type: Mapped[str] = mapped_column(String(120), default="application/octet-stream", nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_confidential: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="attachments")


class ProjectReview(Base):
    __tablename__ = "project_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(40), nullable=False)  # APPROVED, REJECTED, MODIFICATION_REQUESTED, COMMENT
    comments: Mapped[str] = mapped_column(Text, default="", nullable=False)
    rejection_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="reviews")
    reviewer = relationship("User")


class ProjectStatusHistory(Base):
    __tablename__ = "project_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    changed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    from_status: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    from_stage: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    to_stage: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="status_history")
    actor = relationship("User")
