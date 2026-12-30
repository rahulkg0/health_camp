export type UserRole = "admin" | "teacher" | "student";
export type RegistrationMode = "qr_self" | "manual";
export type VerificationStatus = "pending" | "approved" | "rejected";
export type Sex = "female" | "male" | "other";
export type ReviewStatus = "pending_review" | "reviewed" | "follow_up_recommended";
export type MessageStatus = "sent" | "failed" | "manual_fallback";

export interface User {
  id: number;
  username: string;
  full_name: string;
  email: string;
  role: UserRole;
  qualification?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Student {
  id: number;
  user_id?: number | null;
  participant_type?: string;
  student_id_code: string;
  registration_number?: string | null;
  qr_token?: string | null;
  full_name: string;
  age_years: number;
  sex: Sex;
  class_name: string;
  section: string;
  guardian_name: string;
  guardian_whatsapp: string;
  whatsapp_verified: boolean;
  consent_given: boolean;
  consent_timestamp?: string | null;
  consent_withdrawn: boolean;
  consent_notes?: string | null;
  registration_mode: RegistrationMode;
  verification_status: VerificationStatus;
  verified_at?: string | null;
  rejection_reason?: string | null;
  is_anonymized: boolean;
  created_at: string;
  latest_screening_id?: number | null;
  latest_review_status?: ReviewStatus | null;
  latest_report_id?: number | null;
}

export interface Screening {
  id: number;
  student_id: number;
  height_cm: number;
  weight_kg: number;
  bmi: number;
  systolic_bp: number;
  diastolic_bp: number;
  spo2_percent: number;
  temperature_c: number;
  measurement_operator_name: string;
  professional_reviewer_id?: number | null;
  professional_reviewer_name?: string | null;
  reviewer_qualification?: string | null;
  review_status: ReviewStatus;
  clinical_notes?: string | null;
  follow_up_recommended: boolean;
  reviewed_at?: string | null;
  screened_at: string;
}

export interface DashboardAnalytics {
  total_registrations: number;
  pending_verification: number;
  verified_students: number;
  rejected_registrations: number;
  screened_students: number;
  pending_screenings: number;
  reviewed_screenings: number;
  reports_generated: number;
  messages_sent: number;
}

export interface ClassSummaryRow {
  class_name: string;
  section: string;
  total_verified: number;
  screened_count: number;
  pending_screening_count: number;
  reviewed_count: number;
  follow_up_count: number;
  reports_count: number;
}

export interface CampSettings {
  id: number;
  school_name: string;
  camp_name: string;
  camp_code: string;
  public_registration_open: boolean;
  retention_days: number;
  medical_disclaimer: string;
  updated_at: string;
}

export interface AuditLog {
  id: number;
  actor_username: string;
  actor_role: string;
  action: string;
  target_type: string;
  target_id?: string | null;
  details?: string | null;
  ip_address?: string | null;
  created_at: string;
}

export interface WhatsAppLog {
  id: number;
  student_id: number;
  report_id?: number | null;
  recipient_masked: string;
  delivery_mode: string;
  status: MessageStatus;
  provider_message_id?: string | null;
  error_detail?: string | null;
  sent_at: string;
  manual_share_url?: string | null;
}

export interface BackupInfo {
  filename: string;
  created_at: string;
  size_bytes: number;
  encrypted: boolean;
}
