export type Role =
  | "LEARNER"
  | "PARENT"
  | "INSTRUCTOR"
  | "STAFF"
  | "MECHANIC"
  | "OWNER";

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Me {
  id: string;
  username: string;
  first_name: string;
  last_name: string;
  role: Role;
  phone: string | null;
  email?: string;
  email_reminders?: boolean;
  email_verified?: boolean;
  member_id?: string;
  member_since?: string;
  has_active_learner_link?: boolean;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface Course {
  id: string;
  code: string;
  name: string;
  vehicle_type: "CAR" | "SCOOTER" | string;
  price_paise: number;
  pricing: string;
  lesson_count: number | null;
  lesson_minutes: number;
  extra_lesson_price_paise: number;
  is_active: boolean;
  assigned_vehicle?: string | null;
  assigned_vehicle_name?: string;
  assigned_vehicle_registration?: string;
}

export interface Vehicle {
  id: string;
  name: string;
  registration_number: string;
  vehicle_type: "CAR" | "SCOOTER" | string;
  make_model: string;
  fuel_type?: "PETROL" | "DIESEL" | "CNG" | string;
  papers?: Record<string, string>;
  mileage_kmpl?: string | null;
  estimated_mileage_kmpl?: number;
  fuel_cost_per_hour_paise?: number;
  is_dual_control: boolean;
  status: string;
  odometer_km: number;
}

export type EnquirySource =
  | "CALL"
  | "MISSED_CALL"
  | "WALK_IN"
  | "WHATSAPP"
  | "WEBSITE"
  | "GOOGLE"
  | "REFERRAL";

export type EnquiryStatus =
  | "NEW"
  | "CONTACTED"
  | "TRIAL_REQUESTED"
  | "TRIAL_BOOKED"
  | "TRIAL_DONE"
  | "ENROLLED"
  | "LOST";

export type EnquiryTag =
  | "FIRST_TIMER"
  | "NERVOUS"
  | "FEMALE_INSTRUCTOR"
  | "EARLY_MORNING"
  | "WEEKEND_ONLY"
  | "LICENCE_HOLDER"
  | "NEEDS_PICKUP"
  | "AGE_PENDING";

export type LostReason =
  | "PRICE"
  | "TIMING"
  | "DISTANCE"
  | "OTHER_SCHOOL"
  | "NOT_ELIGIBLE"
  | "NO_RESPONSE"
  | "OTHER";

export type ActivityKind =
  | "CALL_OUT"
  | "CALL_IN"
  | "MISSED_CALL"
  | "WHATSAPP_IN"
  | "WHATSAPP_OUT"
  | "VISIT"
  | "NOTE"
  | "STATUS_CHANGE"
  | "ASSIGNMENT"
  | "TRIAL_EVENT";

export type ForWhom = "SELF" | "CHILD";

export type TrialVerdict =
  | "READY_TO_ENROL"
  | "NEEDS_MORE_TIME"
  | "NOT_INTERESTED";

export interface Contact {
  id: string;
  phone: string;
  name: string;
  email: string;
  consent_at: string | null;
  consent_version: string;
  preferred_language: "EN" | "HI" | "MR";
  notes: string;
  enquiries_count: number;
  created_at: string;
}

export interface Activity {
  id: string;
  enquiry: string;
  kind: ActivityKind;
  summary: string;
  actor: string | null;
  actor_name: string | null;
  created_at: string;
}

export interface FollowUp {
  id: string;
  enquiry: string;
  enquiry_name: string;
  enquiry_phone: string;
  due_at: string;
  assigned_to: string | null;
  assigned_to_name: string | null;
  note: string;
  done_at: string | null;
  created_by: string | null;
  created_at: string;
}

export interface TrialSlot {
  window_id: string;
  date: string;
  start_time: string;
  available: boolean;
}

export interface TrialWindow {
  id: string;
  weekday: number | null;
  date: string | null;
  start_time: string;
  vehicle_type: "CAR" | "SCOOTER";
  capacity: number;
  is_active: boolean;
  created_at: string;
}

export interface TrialRequest {
  id: string;
  enquiry: string;
  enquiry_name: string;
  enquiry_phone: string;
  window: string;
  date: string;
  start_time: string;
  vehicle_type: "CAR" | "SCOOTER";
  status: "REQUESTED" | "CONFIRMED" | "DECLINED" | "CANCELLED";
  confirmed_lesson: string | null;
  confirmed_by: string | null;
  confirmed_by_name: string | null;
  decline_reason: string;
  created_at: string;
}

export interface Enquiry {
  id: string;
  name: string;
  phone: string;
  source: EnquirySource;
  course_interest: string | null;
  course_interest_name: string | null;
  has_learner_licence: boolean;
  preferred_time: string;
  pickup_address: string;
  status: EnquiryStatus;
  notes: string;
  created_at: string;
  contact_id: string;
  for_whom: ForWhom;
  learner_name: string;
  learner_date_of_birth: string | null;
  source_detail: string;
  tags: EnquiryTag[];
  assigned_to: string | null;
  assigned_to_name: string | null;
  first_contacted_at: string | null;
  is_overdue: boolean;
  lost_reason: LostReason | "";
  lost_note: string;
  converted_learner: string | null;
}

export interface EnquiryDetail extends Enquiry {
  activities: Activity[];
  followups: FollowUp[];
  trial_requests: TrialRequest[];
  allowed_next_statuses: EnquiryStatus[];
}

export interface CreateEnquiryPayload {
  name: string;
  phone: string;
  source: EnquirySource;
  source_detail?: string;
  course_interest?: string | null;
  has_learner_licence?: boolean;
  preferred_time?: string;
  pickup_address?: string;
  notes?: string;
  for_whom?: ForWhom;
  learner_name?: string;
  learner_date_of_birth?: string | null;
  tags?: EnquiryTag[];
}

export interface DutyStatus {
  user_id: string;
  name: string;
  on_duty: boolean;
  on_duty_date: string;
  staff?: {
    user_id: string;
    name: string;
    role: Role;
    on_duty: boolean;
  }[];
}

export interface MyTrial {
  lesson_id: string;
  start: string;
  end: string;
  status: string;
  learner_name: string;
  pickup_address: string;
  notes: string;
  tags: EnquiryTag[];
  phone: string | null;
}

export interface CrmSummary {
  start: string;
  end: string;
  total_enquiries: number;
  by_source: {
    source: string;
    enquiries: number;
    enrolled: number;
    conversion_pct: number;
  }[];
  by_staff: {
    user_id: string;
    name: string;
    assigned: number;
    enrolled: number;
    conversion_pct: number;
  }[];
  avg_first_response_minutes: number | null;
  lost_reasons: {
    reason: string;
    count: number;
  }[];
}

export interface Learner {
  id: string;
  username: string;
  full_name: string;
  phone: string | null;
  date_of_birth: string | null;
  pickup_address: string;
  prefers_female_instructor: boolean;
}

export interface Instructor {
  id: string;
  user_id: string;
  full_name: string;
  gender: string;
  phone: string;
  shift: string;
  teaches_car: boolean;
  teaches_scooter: boolean;
  is_active: boolean;
  assigned_vehicle?: string | null;
  assigned_vehicle_name?: string;
  assigned_vehicle_registration?: string;
}
