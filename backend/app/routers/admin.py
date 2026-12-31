"""Administrator dashboard, verification, analytics, complaints & security monitoring routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.auth import log_audit, require_roles
from app.config import settings
from app.database import get_db
from app.models import (
    AnalysisReport,
    Appointment,
    AuditLog,
    Complaint,
    ContactMessage,
    DoctorProfile,
    HospitalProfile,
    Notification,
    Scan,
    User,
)
from app.schemas import ComplaintUpdate, DoctorVerifyRequest

router = APIRouter(prefix="/api/admin", tags=["Administration"])


@router.get("/overview")
def admin_overview(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    patients = db.query(User).filter(User.role == "patient").count()
    doctors = db.query(DoctorProfile).count()
    verified_doctors = db.query(DoctorProfile).filter(DoctorProfile.verification_status == "verified").count()
    pending_doctors = db.query(DoctorProfile).filter(DoctorProfile.verification_status == "pending").count()
    hospitals = db.query(HospitalProfile).count()
    scans = db.query(Scan).count()
    reports = db.query(AnalysisReport).all()
    appts = db.query(Appointment).all()
    open_complaints = db.query(Complaint).filter(Complaint.status != "resolved").count()

    modality_counts: dict[str, int] = {}
    for s in db.query(Scan).all():
        modality_counts[s.detected_modality] = modality_counts.get(s.detected_modality, 0) + 1

    model_status_counts: dict[str, int] = {}
    for r in reports:
        model_status_counts[r.model_status] = model_status_counts.get(r.model_status, 0) + 1

    appt_status_counts: dict[str, int] = {}
    for a in appts:
        appt_status_counts[a.status] = appt_status_counts.get(a.status, 0) + 1

    return {
        "metrics": {
            "total_users": total_users,
            "patients": patients,
            "doctors": doctors,
            "verified_doctors": verified_doctors,
            "pending_doctors": pending_doctors,
            "hospitals": hospitals,
            "scans_uploaded": scans,
            "appointments": len(appts),
            "open_complaints": open_complaints,
        },
        "charts": {
            "modality_breakdown": modality_counts,
            "model_status_breakdown": model_status_counts,
            "appointment_status_breakdown": appt_status_counts,
        },
        "ai_system_status": {
            "real_models_enabled": settings.enable_real_models,
            "xray_model": settings.xray_model_name if settings.xray_model_path else "Not Configured",
            "ct_model": settings.ct_model_name if settings.ct_model_path else "Not Configured",
            "whatsapp_cloud_api": "Configured" if settings.whatsapp_configured else "Not Configured",
            "smtp_email": "Configured" if settings.smtp_enabled else "Not Configured",
            "encryption_at_rest": "AES-256-GCM",
        },
    }


@router.get("/users")
def admin_list_users(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "mobile": u.mobile,
            "role": u.role,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.patch("/users/{target_user_id}/toggle-active")
def admin_toggle_user(
    target_user_id: str,
    request: Request,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == target_user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="Admin cannot deactivate own account.")
    target.is_active = not target.is_active
    db.commit()
    log_audit(
        db,
        "admin.user_toggle_active",
        actor=user,
        resource_type="user",
        resource_id=target.id,
        request=request,
        metadata={"is_active": target.is_active},
    )
    return {"id": target.id, "is_active": target.is_active}


@router.get("/doctors")
def admin_list_doctors(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    doctors = db.query(DoctorProfile).order_by(DoctorProfile.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "full_name": d.user.full_name if d.user else "Doctor",
            "email": d.user.email if d.user else None,
            "specialization": d.specialization,
            "qualifications": d.qualifications,
            "registration_number": d.registration_number,
            "verification_doc_ref": d.verification_doc_ref,
            "hospital_name": d.hospital_name,
            "city": d.city,
            "consultation_fee": d.consultation_fee,
            "verification_status": d.verification_status,
            "verification_notes": d.verification_notes,
        }
        for d in doctors
    ]


@router.patch("/doctors/{doctor_id}/verify")
def admin_verify_doctor(
    doctor_id: str,
    payload: DoctorVerifyRequest,
    request: Request,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    dp = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not dp:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")

    dp.verification_status = payload.status
    dp.verification_notes = payload.notes
    dp.verified_at = datetime.now(timezone.utc) if payload.status == "verified" else None

    db.add(
        Notification(
            user_id=dp.user_id,
            title=f"Doctor Verification Status: {payload.status.title()}",
            message=payload.notes or f"Your doctor profile verification status is now '{payload.status}'.",
            category="verification",
        )
    )
    db.commit()
    log_audit(
        db,
        f"admin.doctor_{payload.status}",
        actor=user,
        resource_type="doctor_profile",
        resource_id=dp.id,
        request=request,
    )
    return {"id": dp.id, "verification_status": dp.verification_status}


@router.get("/audit-logs")
def admin_audit_logs(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "actor_role": l.actor_role,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "ip_address": l.ip_address,
            "metadata": json.loads(l.metadata_json or "{}"),
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]


@router.get("/complaints")
def admin_list_complaints(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    items = db.query(Complaint).order_by(Complaint.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "user_id": c.user_id,
            "subject": c.subject,
            "description": c.description,
            "status": c.status,
            "resolution_notes": c.resolution_notes,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in items
    ]


@router.patch("/complaints/{complaint_id}")
def admin_update_complaint(
    complaint_id: str,
    payload: ComplaintUpdate,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    c.status = payload.status
    c.resolution_notes = payload.resolution_notes
    db.commit()
    return {"id": c.id, "status": c.status}


@router.get("/contact-messages")
def admin_list_contacts(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    items = db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).limit(50).all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "email": m.email,
            "phone": m.phone,
            "subject": m.subject,
            "message": m.message,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in items
    ]
