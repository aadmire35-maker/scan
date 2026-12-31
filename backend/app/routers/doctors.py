"""Doctor discovery, profile, dashboard, and independent clinical review routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.auth import get_current_user, log_audit, require_roles
from app.database import get_db
from app.models import AnalysisReport, Appointment, DoctorProfile, Notification, Scan, ShareLink, User
from app.modules.doctor_recommender import recommend_specialties
from app.schemas import DoctorProfileUpdate, DoctorReviewRequest

router = APIRouter(prefix="/api/doctors", tags=["Doctors"])


def serialize_doctor(dp: DoctorProfile) -> dict:
    return {
        "id": dp.id,
        "user_id": dp.user_id,
        "full_name": dp.user.full_name if dp.user else "Doctor",
        "email": dp.user.email if dp.user else None,
        "specialization": dp.specialization,
        "qualifications": dp.qualifications,
        "registration_number": dp.registration_number,
        "verification_doc_ref": dp.verification_doc_ref,
        "experience_years": dp.experience_years,
        "hospital_id": dp.hospital_id,
        "hospital_name": dp.hospital_name,
        "city": dp.city,
        "consultation_fee": dp.consultation_fee,
        "currency": dp.currency,
        "online_consultation": dp.online_consultation,
        "offline_consultation": dp.offline_consultation,
        "languages": dp.languages,
        "bio": dp.bio,
        "phone": dp.phone,
        "whatsapp_number": dp.whatsapp_number,
        "avatar_url": dp.avatar_url,
        "availability": json.loads(dp.availability_json or "[]"),
        "verification_status": dp.verification_status,
        "is_verified": dp.verification_status == "verified",
        "verified_at": dp.verified_at.isoformat() if dp.verified_at else None,
    }


@router.get("")
def search_doctors(
    q: Optional[str] = Query(default=None),
    specialization: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    hospital: Optional[str] = Query(default=None),
    max_fee: Optional[float] = Query(default=None),
    online: Optional[bool] = Query(default=None),
    offline: Optional[bool] = Query(default=None),
    verified_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    query = db.query(DoctorProfile).join(User, DoctorProfile.user_id == User.id).filter(User.is_active == True)

    if verified_only:
        query = query.filter(DoctorProfile.verification_status == "verified")
    if specialization and specialization.lower() != "all":
        query = query.filter(DoctorProfile.specialization.ilike(f"%{specialization}%"))
    if city and city.lower() != "all":
        query = query.filter(DoctorProfile.city.ilike(f"%{city}%"))
    if hospital:
        query = query.filter(DoctorProfile.hospital_name.ilike(f"%{hospital}%"))
    if max_fee is not None:
        query = query.filter(DoctorProfile.consultation_fee <= max_fee)
    if online is True:
        query = query.filter(DoctorProfile.online_consultation == True)
    if offline is True:
        query = query.filter(DoctorProfile.offline_consultation == True)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (User.full_name.ilike(like))
            | (DoctorProfile.specialization.ilike(like))
            | (DoctorProfile.hospital_name.ilike(like))
            | (DoctorProfile.city.ilike(like))
        )

    doctors = query.order_by(DoctorProfile.verification_status.desc(), DoctorProfile.experience_years.desc()).all()
    return [serialize_doctor(d) for d in doctors]


@router.get("/recommend")
def get_recommendations(
    modality: str = Query(default="X-ray"),
    region: str = Query(default="Chest / Thorax"),
    note: str = Query(default=""),
):
    return {
        "disclaimer": "Specialty suggestions help you connect with an appropriate clinician. They are NOT a diagnosis.",
        "recommendations": recommend_specialties(modality, region, note),
    }


@router.get("/me/profile")
def get_my_doctor_profile(user: User = Depends(require_roles("doctor")), db: Session = Depends(get_db)):
    dp = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    if not dp:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")
    return serialize_doctor(dp)


@router.put("/me/profile")
def update_my_doctor_profile(
    payload: DoctorProfileUpdate,
    request: Request,
    user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    dp = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    if not dp:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")

    for field in [
        "specialization",
        "qualifications",
        "registration_number",
        "verification_doc_ref",
        "experience_years",
        "hospital_name",
        "city",
        "consultation_fee",
        "online_consultation",
        "offline_consultation",
        "languages",
        "bio",
        "phone",
        "whatsapp_number",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(dp, field, val)
    if payload.availability is not None:
        dp.availability_json = json.dumps(payload.availability)

    db.commit()
    db.refresh(dp)
    log_audit(db, "doctor.profile_update", actor=user, resource_type="doctor_profile", resource_id=dp.id, request=request)
    return serialize_doctor(dp)


@router.get("/{doctor_id}")
def get_doctor(doctor_id: str, db: Session = Depends(get_db)):
    dp = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not dp:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    return serialize_doctor(dp)


@router.post("/reports/{scan_id}/review")
def submit_doctor_review(
    scan_id: str,
    payload: DoctorReviewRequest,
    request: Request,
    user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    dp = user.doctor_profile
    if not dp:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")

    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan or not scan.analysis_report:
        raise HTTPException(status_code=404, detail="Medical report not found.")

    # Confirm patient consented to share with this doctor (or synthetic demo)
    if not scan.is_synthetic_example:
        shared_appt = (
            db.query(Appointment)
            .filter(
                Appointment.scan_id == scan.id,
                Appointment.doctor_id == dp.id,
                Appointment.consent_share_report == True,
            )
            .first()
        )
        shared_link = (
            db.query(ShareLink)
            .filter(
                ShareLink.scan_id == scan.id,
                ShareLink.doctor_id == dp.id,
                ShareLink.revoked == False,
            )
            .first()
        )
        if not shared_appt and not shared_link:
            raise HTTPException(
                status_code=403,
                detail="Patient has not granted report-sharing consent to your profile for this scan.",
            )

    report = scan.analysis_report
    report.doctor_observations = payload.observations.strip()
    report.doctor_final_assessment = payload.final_assessment.strip()
    report.doctor_review_status = "reviewed"
    report.reviewed_by_doctor_id = dp.id
    report.doctor_reviewed_at = datetime.now(timezone.utc)

    db.add(
        Notification(
            user_id=scan.patient_id,
            title=f"Doctor Review Added by {user.full_name}",
            message=f"{user.full_name} has added an independent clinical assessment to your {scan.detected_modality} report.",
            category="report",
        )
    )
    db.commit()
    log_audit(
        db,
        "report.doctor_review",
        actor=user,
        resource_type="analysis_report",
        resource_id=report.id,
        request=request,
    )
    return {
        "status": "reviewed",
        "scan_id": scan.id,
        "reviewed_by": user.full_name,
        "doctor_observations": report.doctor_observations,
        "doctor_final_assessment": report.doctor_final_assessment,
        "doctor_reviewed_at": report.doctor_reviewed_at.isoformat(),
    }
