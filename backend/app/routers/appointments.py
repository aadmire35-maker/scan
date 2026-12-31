"""Appointment booking, status management & notification routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth import get_current_user, log_audit
from app.database import get_db
from app.models import Appointment, ConsentLog, DoctorProfile, Notification, Scan, User
from app.modules.appointment_service import generate_appointment_code, is_valid_transition
from app.schemas import AppointmentCreateRequest, AppointmentStatusUpdate

router = APIRouter(prefix="/api/appointments", tags=["Appointments"])


def serialize_appointment(a: Appointment, db: Session) -> dict:
    patient = db.query(User).filter(User.id == a.patient_id).first()
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == a.doctor_id).first()
    scan = db.query(Scan).filter(Scan.id == a.scan_id).first() if a.scan_id else None
    return {
        "id": a.id,
        "appointment_code": a.appointment_code,
        "patient_id": a.patient_id,
        "patient_name": patient.full_name if patient else "Patient",
        "patient_mobile": patient.mobile if patient else None,
        "doctor_id": a.doctor_id,
        "doctor_name": doctor.user.full_name if (doctor and doctor.user) else "Doctor",
        "doctor_specialization": doctor.specialization if doctor else "",
        "doctor_whatsapp": doctor.whatsapp_number if doctor else None,
        "hospital_name": doctor.hospital_name if doctor else "",
        "consultation_fee": doctor.consultation_fee if doctor else 0,
        "scan_id": a.scan_id,
        "scan_modality": scan.detected_modality if scan else None,
        "scan_region": scan.anatomical_region if scan else None,
        "consultation_type": a.consultation_type,
        "appointment_date": a.appointment_date,
        "appointment_time": a.appointment_time,
        "status": a.status,
        "patient_notes": a.patient_notes,
        "doctor_notes": a.doctor_notes,
        "consent_share_report": a.consent_share_report,
        "whatsapp_requested": a.whatsapp_requested,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == payload.doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Selected doctor not found.")

    if payload.consultation_type == "online" and not doctor.online_consultation:
        raise HTTPException(status_code=400, detail="This doctor does not offer online consultations.")
    if payload.consultation_type == "offline" and not doctor.offline_consultation:
        raise HTTPException(status_code=400, detail="This doctor does not offer in-person consultations.")

    if payload.scan_id:
        scan = db.query(Scan).filter(Scan.id == payload.scan_id).first()
        if not scan:
            raise HTTPException(status_code=404, detail="Attached medical scan not found.")
        if not scan.is_synthetic_example and scan.patient_id != user.id:
            raise HTTPException(status_code=403, detail="You can only attach your own medical scans.")
        if payload.consent_share_report:
            db.add(
                ConsentLog(
                    user_id=user.id,
                    consent_type="report_share",
                    granted=True,
                    target_id=doctor.id,
                    details_json=json.dumps({"scan_id": scan.id, "via": "appointment_booking"}),
                )
            )

    code = generate_appointment_code()
    appt = Appointment(
        appointment_code=code,
        patient_id=user.id,
        doctor_id=doctor.id,
        hospital_id=payload.hospital_id or doctor.hospital_id,
        scan_id=payload.scan_id,
        consultation_type=payload.consultation_type,
        appointment_date=payload.appointment_date,
        appointment_time=payload.appointment_time,
        status="Pending",
        patient_notes=payload.patient_notes,
        consent_share_report=bool(payload.consent_share_report and payload.scan_id),
        whatsapp_requested=payload.whatsapp_requested,
    )
    db.add(appt)
    db.add(
        Notification(
            user_id=user.id,
            title=f"Appointment Requested ({code})",
            message=f"Your {payload.consultation_type} request with {doctor.user.full_name} on {payload.appointment_date} at {payload.appointment_time} is Pending confirmation.",
            category="appointment",
        )
    )
    db.add(
        Notification(
            user_id=doctor.user_id,
            title=f"New Appointment Request ({code})",
            message=f"{user.full_name} requested a {payload.consultation_type} consultation for {payload.appointment_date} at {payload.appointment_time}.",
            category="appointment",
        )
    )
    db.commit()
    db.refresh(appt)
    log_audit(db, "appointment.create", actor=user, resource_type="appointment", resource_id=appt.id, request=request)
    return serialize_appointment(appt, db)


@router.get("")
def list_appointments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "admin":
        appts = db.query(Appointment).order_by(Appointment.created_at.desc()).all()
    elif user.role == "doctor" and user.doctor_profile:
        appts = (
            db.query(Appointment)
            .filter(Appointment.doctor_id == user.doctor_profile.id)
            .order_by(Appointment.appointment_date.asc(), Appointment.created_at.desc())
            .all()
        )
    else:
        appts = (
            db.query(Appointment)
            .filter(Appointment.patient_id == user.id)
            .order_by(Appointment.appointment_date.asc(), Appointment.created_at.desc())
            .all()
        )
    return [serialize_appointment(a, db) for a in appts]


@router.patch("/{appointment_id}/status")
def update_appointment_status(
    appointment_id: str,
    payload: AppointmentStatusUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found.")

    is_owner = appt.patient_id == user.id
    is_assigned_doctor = bool(user.doctor_profile and appt.doctor_id == user.doctor_profile.id)
    if not (is_owner or is_assigned_doctor or user.role == "admin"):
        raise HTTPException(status_code=403, detail="Not authorized to modify this appointment.")

    if is_owner and not is_assigned_doctor and user.role != "admin":
        if payload.status not in {"Cancelled", "Rescheduled"}:
            raise HTTPException(status_code=403, detail="Patients may only cancel or request rescheduling.")

    if not is_valid_transition(appt.status, payload.status):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition appointment from '{appt.status}' to '{payload.status}'.",
        )

    appt.status = payload.status
    if payload.appointment_date:
        appt.appointment_date = payload.appointment_date
    if payload.appointment_time:
        appt.appointment_time = payload.appointment_time
    if payload.doctor_notes is not None and (is_assigned_doctor or user.role == "admin"):
        appt.doctor_notes = payload.doctor_notes

    # Notify counterpart
    target_user_id = appt.patient_id if is_assigned_doctor else db.query(DoctorProfile).filter(DoctorProfile.id == appt.doctor_id).first().user_id
    db.add(
        Notification(
            user_id=target_user_id,
            title=f"Appointment {payload.status} ({appt.appointment_code})",
            message=f"Appointment {appt.appointment_code} is now {payload.status} ({appt.appointment_date} {appt.appointment_time}).",
            category="appointment",
        )
    )
    db.commit()
    db.refresh(appt)
    log_audit(
        db,
        f"appointment.{payload.status.lower()}",
        actor=user,
        resource_type="appointment",
        resource_id=appt.id,
        request=request,
    )
    return serialize_appointment(appt, db)
