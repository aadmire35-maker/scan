"""SQLAlchemy ORM models for MediScan AI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uid)
    email = Column(String(255), unique=True, index=True, nullable=True)
    mobile = Column(String(32), unique=True, index=True, nullable=True)
    full_name = Column(String(180), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, index=True)  # patient, doctor, admin, hospital
    is_active = Column(Boolean, default=True, nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    mfa_enabled = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    patient_profile = relationship("PatientProfile", back_populates="user", uselist=False)
    doctor_profile = relationship("DoctorProfile", back_populates="user", uselist=False)
    hospital_profile = relationship("HospitalProfile", back_populates="user", uselist=False)


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

    id = Column(String(36), primary_key=True, default=_uid)
    user_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    date_of_birth = Column(String(20), nullable=True)
    sex = Column(String(24), nullable=True)
    city = Column(String(100), nullable=True)
    blood_group = Column(String(12), nullable=True)
    emergency_contact = Column(String(80), nullable=True)
    medical_history_json = Column(Text, default="{}", nullable=False)
    privacy_allow_ai_training = Column(Boolean, default=False, nullable=False)
    privacy_default_deidentify = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    user = relationship("User", back_populates="patient_profile")


class HospitalProfile(Base):
    __tablename__ = "hospital_profiles"

    id = Column(String(36), primary_key=True, default=_uid)
    user_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    registration_number = Column(String(100), nullable=True)
    facility_type = Column(String(60), default="Hospital", nullable=False)  # Hospital / Diagnostic Centre
    city = Column(String(100), nullable=False, index=True)
    address = Column(Text, nullable=True)
    phone = Column(String(40), nullable=True)
    email = Column(String(255), nullable=True)
    accreditation = Column(String(120), nullable=True)
    available_slots_json = Column(Text, default="[]", nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="hospital_profile")
    doctors = relationship("DoctorProfile", back_populates="hospital")


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id = Column(String(36), primary_key=True, default=_uid)
    user_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    hospital_id = Column(String(36), ForeignKey("hospital_profiles.id"), nullable=True)
    specialization = Column(String(120), nullable=False, index=True)
    qualifications = Column(String(255), nullable=False)
    registration_number = Column(String(100), nullable=True)
    verification_doc_ref = Column(String(255), nullable=True)
    experience_years = Column(Integer, default=0, nullable=False)
    hospital_name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=False, index=True)
    consultation_fee = Column(Float, default=500.0, nullable=False)
    currency = Column(String(8), default="INR", nullable=False)
    online_consultation = Column(Boolean, default=True, nullable=False)
    offline_consultation = Column(Boolean, default=True, nullable=False)
    languages = Column(String(160), default="English, Hindi", nullable=False)
    bio = Column(Text, nullable=True)
    phone = Column(String(40), nullable=True)
    whatsapp_number = Column(String(40), nullable=True)
    avatar_url = Column(String(255), nullable=True)
    availability_json = Column(Text, default="[]", nullable=False)
    verification_status = Column(
        String(32), default="pending", nullable=False, index=True
    )  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="doctor_profile")
    hospital = relationship("HospitalProfile", back_populates="doctors")


class Scan(Base):
    __tablename__ = "scans"

    id = Column(String(36), primary_key=True, default=_uid)
    patient_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    series_id = Column(String(64), nullable=True, index=True)
    slice_count = Column(Integer, default=1, nullable=False)
    is_synthetic_example = Column(Boolean, default=False, nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_ext = Column(String(20), nullable=False)
    mime_type = Column(String(120), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    encrypted_storage_path = Column(String(512), nullable=False)
    storage_iv_hex = Column(String(64), nullable=False)
    storage_tag_hex = Column(String(64), nullable=False)
    files_manifest_json = Column(Text, default="[]", nullable=False)  # For multi-slice CT series
    patient_note = Column(Text, nullable=True)
    body_region_hint = Column(String(80), nullable=True)

    # Detected attributes
    detected_modality = Column(String(40), nullable=False)  # X-ray, CT, Other Medical, Non-medical/Unsupported
    modality_confidence = Column(Float, nullable=True)
    modality_source = Column(String(80), nullable=False)
    anatomical_region = Column(String(80), default="Unspecified", nullable=False)
    dicom_metadata_json = Column(Text, default="{}", nullable=False)  # De-identified only

    status = Column(String(40), default="uploaded", nullable=False)  # uploaded, processed, error
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    analysis_report = relationship("AnalysisReport", back_populates="scan", uselist=False)


class AnalysisReport(Base):
    __tablename__ = "analysis_reports"

    id = Column(String(36), primary_key=True, default=_uid)
    scan_id = Column(String(36), ForeignKey("scans.id"), unique=True, nullable=False)
    patient_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    is_synthetic_example = Column(Boolean, default=False, nullable=False)

    # Model execution honesty
    model_status = Column(
        String(40), nullable=False
    )  # completed_validated, not_configured, unsupported_image, insufficient_quality, synthetic_demo
    model_name = Column(String(180), nullable=False)
    model_version = Column(String(64), nullable=True)
    urgency_level = Column(String(32), default="routine", nullable=False)  # routine, prompt, urgent, unknown

    quality_json = Column(Text, default="{}", nullable=False)
    findings_json = Column(Text, default="[]", nullable=False)
    limitations_json = Column(Text, default="[]", nullable=False)
    uncertainty_json = Column(Text, default="{}", nullable=False)
    recommended_specialties_json = Column(Text, default="[]", nullable=False)

    simple_summary = Column(Text, nullable=False)
    professional_summary = Column(Text, nullable=False)
    recommended_next_steps_json = Column(Text, default="[]", nullable=False)

    # Distinct Doctor Final Assessment (never mixed with AI output)
    doctor_review_status = Column(String(32), default="pending_review", nullable=False)  # pending_review, reviewed
    reviewed_by_doctor_id = Column(String(36), ForeignKey("doctor_profiles.id"), nullable=True)
    doctor_observations = Column(Text, nullable=True)
    doctor_final_assessment = Column(Text, nullable=True)
    doctor_reviewed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    scan = relationship("Scan", back_populates="analysis_report")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(String(36), primary_key=True, default=_uid)
    appointment_code = Column(String(32), unique=True, index=True, nullable=False)  # MS-YYYY-XXXX
    patient_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    doctor_id = Column(String(36), ForeignKey("doctor_profiles.id"), nullable=False, index=True)
    hospital_id = Column(String(36), ForeignKey("hospital_profiles.id"), nullable=True)
    scan_id = Column(String(36), ForeignKey("scans.id"), nullable=True)

    consultation_type = Column(String(20), nullable=False)  # online / offline
    appointment_date = Column(String(20), nullable=False, index=True)
    appointment_time = Column(String(20), nullable=False)
    status = Column(
        String(32), default="Pending", nullable=False, index=True
    )  # Pending, Confirmed, Rescheduled, Completed, Cancelled
    patient_notes = Column(Text, nullable=True)
    doctor_notes = Column(Text, nullable=True)
    consent_share_report = Column(Boolean, default=False, nullable=False)
    whatsapp_requested = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class ShareLink(Base):
    __tablename__ = "share_links"

    id = Column(String(36), primary_key=True, default=_uid)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    scan_id = Column(String(36), ForeignKey("scans.id"), nullable=False, index=True)
    patient_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    doctor_id = Column(String(36), ForeignKey("doctor_profiles.id"), nullable=True)
    include_original_image = Column(Boolean, default=True, nullable=False)
    include_ai_summary = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    access_count = Column(Integer, default=0, nullable=False)
    consent_given_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ConsentLog(Base):
    __tablename__ = "consent_logs"

    id = Column(String(36), primary_key=True, default=_uid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    consent_type = Column(String(80), nullable=False)  # report_share, whatsapp_send, ai_training, storage
    granted = Column(Boolean, nullable=False)
    target_id = Column(String(120), nullable=True)
    details_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=_uid)
    actor_user_id = Column(String(36), nullable=True, index=True)
    actor_role = Column(String(32), nullable=True)
    action = Column(String(120), nullable=False, index=True)
    resource_type = Column(String(80), nullable=True)
    resource_id = Column(String(120), nullable=True)
    ip_address = Column(String(64), nullable=True)
    metadata_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=_uid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(180), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(40), default="info", nullable=False)  # appointment, report, verification, system
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(String(36), primary_key=True, default=_uid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    subject = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(32), default="open", nullable=False)  # open, in_review, resolved
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ContactMessage(Base):
    __tablename__ = "contact_messages"

    id = Column(String(36), primary_key=True, default=_uid)
    name = Column(String(160), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(40), nullable=True)
    subject = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
