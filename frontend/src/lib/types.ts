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
  phone: string;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface Course {
  id: string;
  code: string;
  name: string;
  vehicle_type: string;
  price_paise: number;
  pricing: string;
  lesson_count: number | null;
  lesson_minutes: number;
  extra_lesson_price_paise: number;
  is_active: boolean;
}

export interface Vehicle {
  id: string;
  name: string;
  registration_number: string;
  vehicle_type: string;
  make_model: string;
  is_dual_control: boolean;
  status: string;
  odometer_km: number;
}

export type EnquirySource = "CALL" | "WALK_IN" | "WHATSAPP" | "WEBSITE";

export interface Enquiry {
  id: string;
  name: string;
  phone: string;
  source: EnquirySource | string;
  course_interest: string | null;
  course_interest_name: string | null;
  has_learner_licence: boolean;
  preferred_time: string;
  pickup_address: string;
  status: string;
  notes: string;
  created_at: string;
}

export interface CreateEnquiryPayload {
  name: string;
  phone: string;
  source: EnquirySource;
  course_interest: string | null;
  has_learner_licence: boolean;
  preferred_time: string;
  pickup_address: string;
  notes: string;
}

export interface Learner {
  id: string;
  username: string;
  full_name: string;
  phone: string;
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
}
