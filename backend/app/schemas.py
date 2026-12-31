"""Pydantic schemas for request validation and response serialization."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=160)
    email: Optional[str] = Field(default=None, max_length=255)
    mobile: Optional[str] = Field(default=None, max_length=32)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="patient")  # patient, doctor, hospital (admin seeded only)
    # Optional role-specific fields
    specialization: Optional[str] = None
    qualifications: Optional[str] = None
    registration_number: Optional[str] = None
    hospital_name: Optional[str] = None
    facility_type: Optional[str] = "Hospital"
    city: Optional[str] = "Bengaluru"
    consultation_fee: Optional[float] = 600.0
    experience_years: Optional[int] = 1
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    address: Optional[str] = None


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)  # email or mobile
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Dict[str, Any]


class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex: Optional[str] = None
    city: Optional[str] = None
    blood_group: Optional[str] = None
    emergency_contact: Optional[str] = None
    medical_history: Optional[Dict[str, Any]] = None
    privacy_allow_ai_training: Optional[bool] = None
    privacy_default_deidentify: Optional[bool] = None


class DoctorProfileUpdate(BaseModel):
    specialization: Optional[str] = None
    qualifications: Optional[str] = None
    registration_number: Optional[str] = None
    verification_doc_ref: Optional[str] = None
    experience_years: Optional[int] = None
    hospital_name: Optional[str] = None
    city: Optional[str] = None
    consultation_fee: Optional[float] = None
    online_consultation: Optional[bool] = None
    offline_consultation: Optional[bool] = None
    languages: Optional[str] = None
    bio: Optional[str] = None
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    availability: Optional[List[Dict[str, Any]]] = None


class DoctorVerifyRequest(BaseModel):
    status: str = Field(..., pattern="^(verified|rejected|pending)$")
    notes: Optional[str] = None


class DoctorReviewRequest(BaseModel):
    observations: str = Field(..., min_length=3, max_length=4000)
    final_assessment: str = Field(..., min_length=3, max_length=4000)


class AppointmentCreateRequest(BaseModel):
    doctor_id: str
    hospital_id: Optional[str] = None
    scan_id: Optional[str] = None
    consultation_type: str = Field(..., pattern="^(online|offline)$")
    appointment_date: str = Field(..., min_length=8, max_length=20)
    appointment_time: str = Field(..., min_length=3, max_length=20)
    patient_notes: Optional[str] = Field(default="", max_length=1500)
    consent_share_report: bool = False
    whatsapp_requested: bool = False


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Pending|Confirmed|Rescheduled|Completed|Cancelled)$")
    appointment_date: Optional[str] = None
    appointment_time: Optional[str] = None
    doctor_notes: Optional[str] = None


class ShareLinkCreateRequest(BaseModel):
    scan_id: str
    doctor_id: Optional[str] = None
    include_original_image: bool = True
    include_ai_summary: bool = True
    expires_in_hours: int = Field(default=72, ge=1, le=720)
    explicit_consent: bool


class WhatsAppPrepareRequest(BaseModel):
    doctor_id: str
    scan_id: Optional[str] = None
    preferred_date: Optional[str] = "Flexible"
    preferred_time: Optional[str] = "Flexible"
    include_share_link: bool = False
    explicit_consent: bool = False


class WhatsAppSendRequest(WhatsAppPrepareRequest):
    pass


class HospitalSlotUpdate(BaseModel):
    slots: List[Dict[str, Any]]


class ComplaintCreate(BaseModel):
    subject: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=3000)


class ComplaintUpdate(BaseModel):
    status: str = Field(..., pattern="^(open|in_review|resolved)$")
    resolution_notes: Optional[str] = None


class ContactCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    email: str = Field(..., min_length=5, max_length=255)
    phone: Optional[str] = None
    subject: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=10, max_length=3000)
