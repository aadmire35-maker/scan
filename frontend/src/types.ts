export type UserRole = 'patient' | 'doctor' | 'admin' | 'hospital';

export interface User {
  id: string;
  full_name: string;
  email: string | null;
  mobile: string | null;
  role: UserRole;
  email_verified: boolean;
  mfa_enabled: boolean;
  created_at?: string;
  patient_profile?: {
    date_of_birth?: string;
    sex?: string;
    city?: string;
    blood_group?: string;
    emergency_contact?: string;
    medical_history?: Record<string, unknown>;
    privacy_allow_ai_training?: boolean;
    privacy_default_deidentify?: boolean;
  };
  doctor_profile?: {
    id: string;
    specialization: string;
    qualifications: string;
    hospital_name: string;
    city: string;
    consultation_fee: number;
    verification_status: 'pending' | 'verified' | 'rejected';
    experience_years: number;
    online_consultation: boolean;
    offline_consultation: boolean;
    whatsapp_number?: string;
  };
  hospital_profile?: {
    id: string;
    name: string;
    facility_type: string;
    city: string;
    is_verified: boolean;
  };
}

export interface ScanQuality {
  status: string;
  suitable_for_ai_analysis: boolean;
  assessment_type: string;
  metrics: Record<string, number | string | null>;
  issues: string[];
  note: string;
}

export interface ScanFinding {
  label: string;
  confidence?: number;
  calibrated?: boolean;
  region?: string;
  status?: string;
  note?: string;
}

export interface RecommendedSpecialty {
  specialty: string;
  reason: string;
  priority: string;
}

export interface AnalysisReport {
  id: string;
  model_status: 'completed_validated' | 'not_configured' | 'unsupported_image' | 'insufficient_quality' | 'synthetic_demo';
  model_name: string;
  model_version: string | null;
  urgency_level: 'routine' | 'prompt' | 'urgent' | 'unknown';
  quality: ScanQuality;
  findings: ScanFinding[];
  limitations: string[];
  uncertainty: Record<string, unknown>;
  recommended_specialties: RecommendedSpecialty[];
  simple_summary: string;
  professional_summary: string;
  recommended_next_steps: string[];
  doctor_review_status: 'pending_review' | 'reviewed';
  reviewed_by?: { id: string; name: string; specialization: string } | null;
  doctor_observations?: string | null;
  doctor_final_assessment?: string | null;
  doctor_reviewed_at?: string | null;
  created_at?: string;
}

export interface ScanItem {
  id: string;
  patient_id: string;
  patient_name: string;
  series_id: string | null;
  slice_count: number;
  is_synthetic_example: boolean;
  original_filename: string;
  file_ext: string;
  mime_type: string;
  file_size_bytes: number;
  patient_note?: string | null;
  detected_modality: string;
  modality_confidence: number | null;
  modality_source: string;
  anatomical_region: string;
  dicom_metadata: Record<string, unknown>;
  status: string;
  created_at: string;
  image_preview_url: string;
  pdf_report_url: string;
  report: AnalysisReport | null;
}

export interface Doctor {
  id: string;
  user_id: string;
  full_name: string;
  email: string | null;
  specialization: string;
  qualifications: string;
  registration_number: string | null;
  verification_doc_ref?: string | null;
  experience_years: number;
  hospital_id: string | null;
  hospital_name: string;
  city: string;
  consultation_fee: number;
  currency: string;
  online_consultation: boolean;
  offline_consultation: boolean;
  languages: string;
  bio: string | null;
  phone: string | null;
  whatsapp_number: string | null;
  availability: { day: string; slots: string[] }[];
  verification_status: 'pending' | 'verified' | 'rejected';
  is_verified: boolean;
}

export interface AppointmentItem {
  id: string;
  appointment_code: string;
  patient_id: string;
  patient_name: string;
  patient_mobile?: string | null;
  doctor_id: string;
  doctor_name: string;
  doctor_specialization: string;
  doctor_whatsapp?: string | null;
  hospital_name: string;
  consultation_fee: number;
  scan_id: string | null;
  scan_modality?: string | null;
  scan_region?: string | null;
  consultation_type: 'online' | 'offline';
  appointment_date: string;
  appointment_time: string;
  status: 'Pending' | 'Confirmed' | 'Rescheduled' | 'Completed' | 'Cancelled';
  patient_notes?: string | null;
  doctor_notes?: string | null;
  consent_share_report: boolean;
  whatsapp_requested: boolean;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: string;
  is_read: boolean;
  created_at: string;
}

export interface SystemStatus {
  app_name: string;
  ai_models: {
    real_models_enabled: boolean;
    xray_model_status: string;
    xray_model_name: string;
    ct_model_status: string;
    ct_model_name: string;
    honesty_policy: string;
  };
  integrations: {
    whatsapp_cloud_api: string;
    smtp_email: string;
    encryption_at_rest: string;
    pdf_export: string;
  };
  medical_disclaimer: string;
}
