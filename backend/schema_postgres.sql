-- =============================================================================
-- MediScan AI — PostgreSQL / Supabase Production Schema with Row-Level Security
-- Aligns with backend/app/models.py and Indian DPDP Act privacy requirements.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE,
    mobile VARCHAR(32) UNIQUE,
    full_name VARCHAR(180) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL CHECK (role IN ('patient', 'doctor', 'admin', 'hospital')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    email_verified BOOLEAN NOT NULL DEFAULT FALSE,
    mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS patient_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date_of_birth VARCHAR(20),
    sex VARCHAR(24),
    city VARCHAR(100),
    blood_group VARCHAR(12),
    emergency_contact VARCHAR(80),
    medical_history_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    privacy_allow_ai_training BOOLEAN NOT NULL DEFAULT FALSE,
    privacy_default_deidentify BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS hospital_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    registration_number VARCHAR(100),
    facility_type VARCHAR(60) NOT NULL DEFAULT 'Hospital',
    city VARCHAR(100) NOT NULL,
    address TEXT,
    phone VARCHAR(40),
    email VARCHAR(255),
    accreditation VARCHAR(120),
    available_slots_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS doctor_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hospital_id UUID REFERENCES hospital_profiles(id) ON DELETE SET NULL,
    specialization VARCHAR(120) NOT NULL,
    qualifications VARCHAR(255) NOT NULL,
    registration_number VARCHAR(100),
    verification_doc_ref VARCHAR(255),
    experience_years INT NOT NULL DEFAULT 0,
    hospital_name VARCHAR(200) NOT NULL,
    city VARCHAR(100) NOT NULL,
    consultation_fee NUMERIC(10,2) NOT NULL DEFAULT 500,
    currency VARCHAR(8) NOT NULL DEFAULT 'INR',
    online_consultation BOOLEAN NOT NULL DEFAULT TRUE,
    offline_consultation BOOLEAN NOT NULL DEFAULT TRUE,
    languages VARCHAR(160) NOT NULL DEFAULT 'English, Hindi',
    bio TEXT,
    phone VARCHAR(40),
    whatsapp_number VARCHAR(40),
    avatar_url VARCHAR(255),
    availability_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    verification_status VARCHAR(32) NOT NULL DEFAULT 'pending'
        CHECK (verification_status IN ('pending', 'verified', 'rejected')),
    verification_notes TEXT,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS scans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    series_id VARCHAR(64),
    slice_count INT NOT NULL DEFAULT 1,
    is_synthetic_example BOOLEAN NOT NULL DEFAULT FALSE,
    original_filename VARCHAR(255) NOT NULL,
    file_ext VARCHAR(20) NOT NULL,
    mime_type VARCHAR(120) NOT NULL,
    file_size_bytes INT NOT NULL,
    encrypted_storage_path VARCHAR(512) NOT NULL,
    storage_iv_hex VARCHAR(64) NOT NULL,
    storage_tag_hex VARCHAR(64) NOT NULL,
    files_manifest_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    patient_note TEXT,
    body_region_hint VARCHAR(80),
    detected_modality VARCHAR(40) NOT NULL,
    modality_confidence FLOAT,
    modality_source VARCHAR(80) NOT NULL,
    anatomical_region VARCHAR(80) NOT NULL DEFAULT 'Unspecified',
    dicom_metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(40) NOT NULL DEFAULT 'uploaded',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analysis_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID UNIQUE NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    is_synthetic_example BOOLEAN NOT NULL DEFAULT FALSE,
    model_status VARCHAR(40) NOT NULL,
    model_name VARCHAR(180) NOT NULL,
    model_version VARCHAR(64),
    urgency_level VARCHAR(32) NOT NULL DEFAULT 'routine',
    quality_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    findings_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    limitations_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    uncertainty_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    recommended_specialties_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    simple_summary TEXT NOT NULL,
    professional_summary TEXT NOT NULL,
    recommended_next_steps_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    doctor_review_status VARCHAR(32) NOT NULL DEFAULT 'pending_review',
    reviewed_by_doctor_id UUID REFERENCES doctor_profiles(id),
    doctor_observations TEXT,
    doctor_final_assessment TEXT,
    doctor_reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    appointment_code VARCHAR(32) UNIQUE NOT NULL,
    patient_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    doctor_id UUID NOT NULL REFERENCES doctor_profiles(id) ON DELETE CASCADE,
    hospital_id UUID REFERENCES hospital_profiles(id) ON DELETE SET NULL,
    scan_id UUID REFERENCES scans(id) ON DELETE SET NULL,
    consultation_type VARCHAR(20) NOT NULL CHECK (consultation_type IN ('online', 'offline')),
    appointment_date VARCHAR(20) NOT NULL,
    appointment_time VARCHAR(20) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Confirmed', 'Rescheduled', 'Completed', 'Cancelled')),
    patient_notes TEXT,
    doctor_notes TEXT,
    consent_share_report BOOLEAN NOT NULL DEFAULT FALSE,
    whatsapp_requested BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS share_links (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token_hash VARCHAR(128) UNIQUE NOT NULL,
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    doctor_id UUID REFERENCES doctor_profiles(id) ON DELETE SET NULL,
    include_original_image BOOLEAN NOT NULL DEFAULT TRUE,
    include_ai_summary BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked BOOLEAN NOT NULL DEFAULT FALSE,
    access_count INT NOT NULL DEFAULT 0,
    consent_given_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS consent_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    consent_type VARCHAR(80) NOT NULL,
    granted BOOLEAN NOT NULL,
    target_id VARCHAR(120),
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id UUID,
    actor_role VARCHAR(32),
    action VARCHAR(120) NOT NULL,
    resource_type VARCHAR(80),
    resource_id VARCHAR(120),
    ip_address VARCHAR(64),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(180) NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(40) NOT NULL DEFAULT 'info',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    subject VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'in_review', 'resolved')),
    resolution_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS contact_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(160) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(40),
    subject VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enable Row-Level Security (Supabase compatible)
ALTER TABLE patient_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE scans ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE share_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE consent_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;

-- Example RLS Policies (auth.uid() provided by Supabase Auth)
CREATE POLICY patient_own_scans ON scans FOR ALL USING (patient_id = auth.uid());
CREATE POLICY patient_own_reports ON analysis_reports FOR ALL USING (patient_id = auth.uid());
CREATE POLICY patient_own_consent ON consent_logs FOR ALL USING (user_id = auth.uid());
CREATE POLICY patient_own_notifications ON notifications FOR ALL USING (user_id = auth.uid());
