export type RoleName =
  | 'STUDENT'
  | 'FACULTY'
  | 'LAB_ADMIN'
  | 'INCUBATION_ADMIN'
  | 'MSME_PARTNER'
  | 'NGO_PARTNER'
  | 'SUPER_ADMIN';

export type LifecycleStage = 'SEED' | 'SPROUT' | 'SAPLING' | 'HARVEST';

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string;
  role_name: RoleName;
  role_display: string;
  department_id?: number | null;
  department_code?: string | null;
  department_name?: string | null;
  is_active: boolean;
  approval_status: string;
  is_demo_account: boolean;
  created_at: string;
  profile_details: Record<string, any>;
}

export interface DemoAccount {
  id: number;
  email: string;
  full_name: string;
  role_name: RoleName;
  role_display: string;
  department_code?: string | null;
}

export interface Department {
  id: number;
  code: string;
  name: string;
  head_name: string;
  building: string;
  is_active: boolean;
}

export interface ProjectCategory {
  id: number;
  name: string;
  slug: string;
  description: string;
}

export interface EquipmentItem {
  id: number;
  laboratory_id: number;
  laboratory_name: string;
  laboratory_code: string;
  name: string;
  sku: string;
  category: string;
  specifications: string;
  total_quantity: number;
  available_stock: number;
  reserved_stock: number;
  maintenance_status: string;
  updated_at?: string;
}

export interface LabAllocationItem {
  id: number;
  equipment_id: number;
  equipment_name: string;
  sku: string;
  quantity: number;
  status: string;
  permission_code?: string | null;
  allocated_at?: string | null;
  returned_at?: string | null;
}

export interface LabRequestItem {
  id: number;
  permission_id?: string | null;
  project_id: number;
  project_title: string;
  project_reference_id: string;
  requested_by: number;
  requester_name: string;
  laboratory_id: number;
  laboratory_name: string;
  laboratory_location: string;
  status: string;
  usage_duration: string;
  preferred_dates: string;
  scheduled_slot: string;
  purpose: string;
  remarks: string;
  created_at: string;
  allocations: LabAllocationItem[];
}

export interface ProjectEvaluation {
  id: number;
  partner_id: number;
  partner_name: string;
  organization_name: string;
  feasibility_score: number;
  innovation_score: number;
  social_impact_score: number;
  market_potential_score: number;
  scalability_score: number;
  overall_score: number;
  technical_feedback: string;
  suggested_improvements: string;
  deployment_interest: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  reference_id: string;
  approval_reference_id?: string | null;
  title: string;
  description: string;
  department_id: number;
  department_code: string;
  department_name: string;
  category_id: number;
  category_name: string;
  team_name: string;
  team_leader_name: string;
  contact_email: string;
  owner_id: number;
  owner_name: string;
  mentor_id?: number | null;
  mentor_name?: string | null;
  problem_statement: string;
  proposed_solution: string;
  technologies_used: string;
  innovation_description: string;
  expected_impact: string;
  project_objectives: string;
  preferred_lab_id?: number | null;
  preferred_lab_name?: string | null;
  required_components: string;
  expected_usage_duration: string;
  preferred_dates: string;
  additional_requirements: string;
  estimated_budget: number;
  funding_requirements: string;
  lifecycle_stage: LifecycleStage;
  status: string;
  completion_percentage: number;
  is_public_discoverable: boolean;
  is_featured: boolean;
  share_contact_with_partners: boolean;
  is_demo_seed: boolean;
  ai_summary?: Record<string, any> | null;
  ai_suggested_category?: string;
  rejection_reason?: string;
  faculty_remarks?: string;
  average_evaluation?: {
    count: number;
    feasibility: number;
    innovation: number;
    social_impact: number;
    market_potential: number;
    scalability: number;
    overall: number;
  } | null;
  created_at: string;
  updated_at: string;
  members: Array<{ id: number; name: string; roll_number: string; email: string; role_in_team: string }>;
  attachments: Array<{ id: number; file_name: string; file_type: string; mime_type: string; file_size_bytes: number; is_confidential: boolean; created_at: string }>;
  reviews: Array<{ id: number; decision: string; comments: string; rejection_reason: string; reviewer_name: string; created_at: string }>;
  status_history: Array<{ id: number; from_status: string; to_status: string; from_stage: string; to_stage: string; note: string; changed_by_name: string; created_at: string }>;
  lab_requests: LabRequestItem[];
  evaluations: ProjectEvaluation[];
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  notification_type: string;
  link_url: string;
  is_read: boolean;
  created_at: string;
}
