"""Central export of all SQLAlchemy models for Alembic and application code."""

from app.models.users import (
    Department,
    FacultyProfile,
    PartnerProfile,
    PasswordResetToken,
    Role,
    StudentProfile,
    User,
    UserSession,
)
from app.models.projects import (
    Project,
    ProjectAttachment,
    ProjectCategory,
    ProjectMember,
    ProjectReview,
    ProjectStatusHistory,
)
from app.models.labs import (
    Equipment,
    EquipmentAllocation,
    Laboratory,
    LabRequest,
)
from app.models.partners import (
    CollaborationRequest,
    MentorshipRequest,
    Message,
    PartnerEvaluation,
    SavedProject,
)
from app.models.system import (
    AIAnalysis,
    AuditLog,
    EmailOutbox,
    Notification,
    SystemSetting,
)

__all__ = [
    "Role",
    "Department",
    "User",
    "StudentProfile",
    "FacultyProfile",
    "PartnerProfile",
    "UserSession",
    "PasswordResetToken",
    "ProjectCategory",
    "Project",
    "ProjectMember",
    "ProjectAttachment",
    "ProjectReview",
    "ProjectStatusHistory",
    "Laboratory",
    "Equipment",
    "LabRequest",
    "EquipmentAllocation",
    "PartnerEvaluation",
    "CollaborationRequest",
    "MentorshipRequest",
    "Message",
    "SavedProject",
    "Notification",
    "EmailOutbox",
    "AIAnalysis",
    "AuditLog",
    "SystemSetting",
]
