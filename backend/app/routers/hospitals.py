"""Hospital & Diagnostic Centre management routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.database import get_db
from app.models import Appointment, DoctorProfile, HospitalProfile, User
from app.schemas import HospitalSlotUpdate

router = APIRouter(prefix="/api/hospitals", tags=["Hospitals & Diagnostic Centres"])


@router.get("")
def list_hospitals(db: Session = Depends(get_db)):
    hospitals = db.query(HospitalProfile).order_by(HospitalProfile.is_verified.desc(), HospitalProfile.name.asc()).all()
    return [
        {
            "id": h.id,
            "name": h.name,
            "facility_type": h.facility_type,
            "city": h.city,
            "address": h.address,
            "phone": h.phone,
            "email": h.email,
            "accreditation": h.accreditation,
            "is_verified": h.is_verified,
            "available_slots": json.loads(h.available_slots_json or "[]"),
            "doctor_count": len(h.doctors),
        }
        for h in hospitals
    ]


@router.get("/dashboard")
def hospital_dashboard(user: User = Depends(require_roles("hospital")), db: Session = Depends(get_db)):
    hp = db.query(HospitalProfile).filter(HospitalProfile.user_id == user.id).first()
    if not hp:
        raise HTTPException(status_code=404, detail="Hospital profile not found.")

    doctors = db.query(DoctorProfile).filter(DoctorProfile.hospital_id == hp.id).all()
    doctor_ids = [d.id for d in doctors]
    appointments = (
        db.query(Appointment)
        .filter((Appointment.hospital_id == hp.id) | (Appointment.doctor_id.in_(doctor_ids) if doctor_ids else False))
        .order_by(Appointment.created_at.desc())
        .all()
    )

    return {
        "hospital": {
            "id": hp.id,
            "name": hp.name,
            "facility_type": hp.facility_type,
            "registration_number": hp.registration_number,
            "city": hp.city,
            "address": hp.address,
            "phone": hp.phone,
            "accreditation": hp.accreditation,
            "is_verified": hp.is_verified,
            "available_slots": json.loads(hp.available_slots_json or "[]"),
        },
        "doctors": [
            {
                "id": d.id,
                "full_name": d.user.full_name if d.user else "Doctor",
                "specialization": d.specialization,
                "qualifications": d.qualifications,
                "city": d.city,
                "consultation_fee": d.consultation_fee,
                "verification_status": d.verification_status,
            }
            for d in doctors
        ],
        "referrals": [
            {
                "id": a.id,
                "appointment_code": a.appointment_code,
                "appointment_date": a.appointment_date,
                "appointment_time": a.appointment_time,
                "consultation_type": a.consultation_type,
                "status": a.status,
                "has_shared_report": bool(a.scan_id and a.consent_share_report),
            }
            for a in appointments
        ],
        "stats": {
            "total_doctors": len(doctors),
            "verified_doctors": sum(1 for d in doctors if d.verification_status == "verified"),
            "total_referrals": len(appointments),
            "pending_referrals": sum(1 for a in appointments if a.status == "Pending"),
        },
    }


@router.put("/slots")
def update_hospital_slots(
    payload: HospitalSlotUpdate,
    user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    hp = db.query(HospitalProfile).filter(HospitalProfile.user_id == user.id).first()
    if not hp:
        raise HTTPException(status_code=404, detail="Hospital profile not found.")
    hp.available_slots_json = json.dumps(payload.slots)
    db.commit()
    return {"updated": True, "available_slots": payload.slots}
