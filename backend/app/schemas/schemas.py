"""Pydantic v2 request and response schemas for SEEDS API."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    display_name: str


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    head_name: str
    building: str
    is_active: bool


class DepartmentCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=150)
    head_name: str = ""
    building: str = "Main Academic Block"


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    role_name: str = Field(default="STUDENT")
    phone: str = ""
    department_id: Optional[int] = None
    roll_number: Optional[str] = None
    program: Optional[str] = "B.Tech"
    year_of_study: Optional[int] = 3
    employee_id: Optional[str] = None
    designation: Optional[str] = None
    organization_name: Optional[str] = None
    partner_type: Optional[str] = "MSME"
    industry_sector: Optional[str] = None


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[int] = None
    skills: Optional[str] = None
    bio: Optional[str] = None
    specialization: Optional[str] = None
    office_room: Optional[str] = None
    organization_name: Optional[str] = None
    industry_sector: Optional[str] = None
    website: Optional[str] = None
    location: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    phone: str
    role_name: str
    role_display: str
    department_id: Optional[int] = None
    department_code: Optional[str] = None
    department_name: Optional[str] = None
    is_active: bool
    approval_status: str
    is_demo_account: bool
    created_at: datetime
    profile_details: dict[str, Any] = Field(default_factory=dict)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProjectMemberInput(BaseModel):
    name: str
    roll_number: str = ""
    email: str = ""
    role_in_team: str = "Member"


class LabEquipmentItemInput(BaseModel):
    equipment_id: int
    quantity: int = Field(default=1, ge=1, le=50)


class ProjectCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    description: str = Field(..., min_length=10)
    department_id: int
    team_name: str = Field(..., min_length=2, max_length=120)
    team_leader_name: str = Field(..., min_length=2, max_length=120)
    contact_email: EmailStr
    members: List[ProjectMemberInput] = Field(default_factory=list)

    problem_statement: str = Field(..., min_length=10)
    proposed_solution: str = Field(..., min_length=10)
    category_id: int
    technologies_used: str = ""
    innovation_description: str = ""
    expected_impact: str = ""
    project_objectives: str = ""

    preferred_lab_id: Optional[int] = None
    required_components: str = ""
    expected_usage_duration: str = "4 Weeks"
    preferred_dates: str = ""
    additional_requirements: str = ""
    requested_equipment: List[LabEquipmentItemInput] = Field(default_factory=list)

    estimated_budget: float = Field(default=0.0, ge=0)
    funding_requirements: str = ""
    is_draft: bool = False
    submission_key: Optional[str] = Field(default=None, min_length=16, max_length=100)


class ProjectUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    department_id: Optional[int] = None
    team_name: Optional[str] = None
    team_leader_name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    problem_statement: Optional[str] = None
    proposed_solution: Optional[str] = None
    category_id: Optional[int] = None
    technologies_used: Optional[str] = None
    innovation_description: Optional[str] = None
    expected_impact: Optional[str] = None
    project_objectives: Optional[str] = None
    preferred_lab_id: Optional[int] = None
    required_components: Optional[str] = None
    expected_usage_duration: Optional[str] = None
    preferred_dates: Optional[str] = None
    additional_requirements: Optional[str] = None
    estimated_budget: Optional[float] = None
    funding_requirements: Optional[str] = None
    resubmit: bool = False


class ProjectReviewActionRequest(BaseModel):
    decision: str  # APPROVED, REJECTED, MODIFICATION_REQUESTED, COMMENT
    comments: str = ""
    rejection_reason: str = ""
    mentor_id: Optional[int] = None
    is_public_discoverable: Optional[bool] = None
    scheduled_slot: Optional[str] = None


class ProjectStageUpdateRequest(BaseModel):
    lifecycle_stage: str  # SEED, SPROUT, SAPLING, HARVEST
    status: Optional[str] = None
    is_public_discoverable: Optional[bool] = None
    is_featured: Optional[bool] = None
    share_contact_with_partners: Optional[bool] = None
    note: str = ""


class EquipmentCreateRequest(BaseModel):
    laboratory_id: int
    name: str = Field(..., min_length=2, max_length=150)
    sku: str = Field(..., min_length=2, max_length=60)
    category: str = "Electronics & IoT"
    specifications: str = ""
    total_quantity: int = Field(..., ge=1)
    available_stock: Optional[int] = None
    maintenance_status: str = "OPERATIONAL"


class EquipmentUpdateRequest(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    specifications: Optional[str] = None
    total_quantity: Optional[int] = Field(default=None, ge=0)
    available_stock: Optional[int] = Field(default=None, ge=0)
    maintenance_status: Optional[str] = None


class LabRequestCreate(BaseModel):
    project_id: int
    laboratory_id: int
    usage_duration: str = "4 Weeks"
    preferred_dates: str = ""
    purpose: str = ""
    items: List[LabEquipmentItemInput] = Field(..., min_length=1)


class LabRequestDecision(BaseModel):
    action: str  # FACULTY_APPROVE, LAB_APPROVE, REJECT
    scheduled_slot: str = "Mon-Fri, 2:00 PM - 5:00 PM"
    remarks: str = ""


class PartnerEvaluationCreate(BaseModel):
    feasibility_score: float = Field(..., ge=1, le=10)
    innovation_score: float = Field(..., ge=1, le=10)
    social_impact_score: float = Field(..., ge=1, le=10)
    market_potential_score: float = Field(..., ge=1, le=10)
    scalability_score: float = Field(..., ge=1, le=10)
    technical_feedback: str = ""
    suggested_improvements: str = ""
    deployment_interest: bool = False


class CollaborationRequestCreate(BaseModel):
    project_id: int
    collaboration_type: str = "Pilot Deployment"
    proposal_message: str = Field(..., min_length=5)
    proposed_support: str = ""


class CollaborationStatusUpdate(BaseModel):
    status: str  # ACCEPTED, IN_DISCUSSION, DECLINED
    response_note: str = ""


class MentorshipRequestCreate(BaseModel):
    project_id: int
    mentor_id: Optional[int] = None
    topic: str = Field(..., min_length=3, max_length=200)
    message: str = ""


class MessageCreate(BaseModel):
    project_id: Optional[int] = None
    recipient_id: int
    subject: str = "SEEDS Project Discussion"
    body: str = Field(..., min_length=1)


class AIAnalyzePayload(BaseModel):
    title: str
    description: str = ""
    problem_statement: str = ""
    proposed_solution: str = ""
    expected_impact: str = ""
    estimated_budget: float = 0.0
    project_id: Optional[int] = None
