"""Authentication, user profile, consent preferences & RBAC routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    log_audit,
    verify_password,
)
from app.database import get_db
from app.models import (
    ConsentLog,
    DoctorProfile,
    HospitalProfile,
    Notification,
    PatientProfile,
    User,
)
from app.schemas import LoginRequest, PatientProfileUpdate, RegisterRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def serialize_user(user: User) -> dict:
    data = {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "mobile": user.mobile,
        "role": user.role,
        "email_verified": user.email_verified,
        "mfa_enabled": user.mfa_enabled,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if user.patient_profile:
        pp = user.patient_profile
        data["patient_profile"] = {
            "date_of_birth": pp.date_of_birth,
            "sex": pp.sex,
            "city": pp.city,
            "blood_group": pp.blood_group,
            "emergency_contact": pp.emergency_contact,
            "medical_history": json.loads(pp.medical_history_json or "{}"),
            "privacy_allow_ai_training": pp.privacy_allow_ai_training,
            "privacy_default_deidentify": pp.privacy_default_deidentify,
        }
    if user.doctor_profile:
        dp = user.doctor_profile
        data["doctor_profile"] = {
            "id": dp.id,
            "specialization": dp.specialization,
            "qualifications": dp.qualifications,
            "hospital_name": dp.hospital_name,
            "city": dp.city,
            "consultation_fee": dp.consultation_fee,
            "verification_status": dp.verification_status,
            "experience_years": dp.experience_years,
            "online_consultation": dp.online_consultation,
            "offline_consultation": dp.offline_consultation,
            "whatsapp_number": dp.whatsapp_number,
        }
    if user.hospital_profile:
        hp = user.hospital_profile
        data["hospital_profile"] = {
            "id": hp.id,
            "name": hp.name,
            "facility_type": hp.facility_type,
            "city": hp.city,
            "is_verified": hp.is_verified,
        }
    return data


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not payload.email and not payload.mobile:
        raise HTTPException(
            status_code=400, detail="Please provide either an email address or a mobile number."
        )
    if payload.role not in {"patient", "doctor", "hospital"}:
        raise HTTPException(
            status_code=400,
            detail="Self-registration is allowed for patient, doctor, or hospital accounts.",
        )

    email = payload.email.strip().lower() if payload.email else None
    mobile = payload.mobile.strip() if payload.mobile else None

    existing = db.query(User).filter(
        or_(
            User.email == email if email else False,
            User.mobile == mobile if mobile else False,
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=409, detail="An account with that email or mobile number already exists."
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        mobile=mobile,
        password_hash=hash_password(payload.password),
        role=payload.role,
        email_verified=False,
    )
    db.add(user)
    db.flush()

    if payload.role == "patient":
        db.add(PatientProfile(user_id=user.id, city=payload.city or ""))
    elif payload.role == "doctor":
        db.add(
            DoctorProfile(
                user_id=user.id,
                specialization=payload.specialization or "General Physician",
                qualifications=payload.qualifications or "MBBS",
                registration_number=payload.registration_number or "Pending submission",
                experience_years=int(payload.experience_years or 1),
                hospital_name=payload.hospital_name or "Independent Clinic",
                city=payload.city or "Bengaluru",
                consultation_fee=float(payload.consultation_fee or 600.0),
                phone=payload.phone or mobile,
                whatsapp_number=payload.whatsapp_number or mobile,
                verification_status="pending",
                availability_json=json.dumps([
                    {"day": "Monday", "slots": ["10:00", "12:00", "16:00"]},
                    {"day": "Wednesday", "slots": ["10:00", "15:00"]},
                    {"day": "Friday", "slots": ["11:00", "17:00"]},
                ]),
            )
        )
        # Alert admins
        admins = db.query(User).filter(User.role == "admin").all()
        for adm in admins:
            db.add(
                Notification(
                    user_id=adm.id,
                    title="New Doctor Verification Request",
                    message=f"{user.full_name} ({payload.specialization or 'General Physician'}) registered and awaits verification.",
                    category="verification",
                )
            )
    elif payload.role == "hospital":
        db.add(
            HospitalProfile(
                user_id=user.id,
                name=payload.hospital_name or payload.full_name.strip(),
                registration_number=payload.registration_number,
                facility_type=payload.facility_type or "Hospital",
                city=payload.city or "Bengaluru",
                address=payload.address or "",
                phone=payload.phone or mobile,
                email=email,
                is_verified=False,
                available_slots_json=json.dumps([
                    {"day": "Mon–Fri", "slots": ["09:00", "11:00", "14:00", "16:30"]},
                ]),
            )
        )

    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to MediScan AI",
            message="Your account has been created. Remember: AI findings are preliminary and always require clinical review.",
            category="system",
        )
    )
    db.commit()
    db.refresh(user)
    log_audit(db, "user.register", actor=user, resource_type="user", resource_id=user.id, request=request)

    token, expires_in = create_access_token(user)
    return TokenResponse(access_token=token, expires_in=expires_in, user=serialize_user(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    user = db.query(User).filter(
        or_(User.email == ident.lower(), User.mobile == ident)
    ).first()
    if not user or not verify_password(payload.password, user.password_hash):
        log_audit(db, "user.login_failed", resource_type="auth", metadata={"identifier": ident[:60]}, request=request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/mobile or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended. Please contact support.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    log_audit(db, "user.login", actor=user, resource_type="user", resource_id=user.id, request=request)

    token, expires_in = create_access_token(user)
    return TokenResponse(access_token=token, expires_in=expires_in, user=serialize_user(user))


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.put("/patient-profile")
def update_patient_profile(
    payload: PatientProfileUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name and payload.full_name.strip():
        user.full_name = payload.full_name.strip()
    pp = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not pp:
        pp = PatientProfile(user_id=user.id)
        db.add(pp)
        db.flush()

    for field in ["date_of_birth", "sex", "city", "blood_group", "emergency_contact"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(pp, field, val)
    if payload.medical_history is not None:
        pp.medical_history_json = json.dumps(payload.medical_history)
    if payload.privacy_allow_ai_training is not None:
        pp.privacy_allow_ai_training = payload.privacy_allow_ai_training
        db.add(
            ConsentLog(
                user_id=user.id,
                consent_type="ai_training",
                granted=payload.privacy_allow_ai_training,
                details_json=json.dumps({"source": "patient_profile_settings"}),
            )
        )
    if payload.privacy_default_deidentify is not None:
        pp.privacy_default_deidentify = payload.privacy_default_deidentify

    db.commit()
    db.refresh(user)
    log_audit(db, "patient.profile_update", actor=user, resource_type="patient_profile", resource_id=pp.id, request=request)
    return serialize_user(user)


@router.get("/consent-logs")
def get_consent_logs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    logs = (
        db.query(ConsentLog)
        .filter(ConsentLog.user_id == user.id)
        .order_by(ConsentLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": l.id,
            "consent_type": l.consent_type,
            "granted": l.granted,
            "target_id": l.target_id,
            "details": json.loads(l.details_json or "{}"),
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
