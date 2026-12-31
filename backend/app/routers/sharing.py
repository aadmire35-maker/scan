"""Time-limited secure report sharing & official WhatsApp Business Cloud API routes."""

from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth import get_current_user, log_audit
from app.config import settings
from app.database import get_db
from app.models import ConsentLog, DoctorProfile, Scan, ShareLink, User
from app.modules.whatsapp_integration import (
    build_consultation_message,
    build_safe_wame_link,
    send_whatsapp_cloud_message,
)
from app.schemas import ShareLinkCreateRequest, WhatsAppPrepareRequest, WhatsAppSendRequest

router = APIRouter(prefix="/api/sharing", tags=["Secure Sharing & WhatsApp"])


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@router.post("/links", status_code=status.HTTP_201_CREATED)
def create_share_link(
    payload: ShareLinkCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.explicit_consent:
        raise HTTPException(
            status_code=400,
            detail="Explicit patient consent is required before generating a shareable medical report link.",
        )

    scan = db.query(Scan).filter(Scan.id == payload.scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")
    if not scan.is_synthetic_example and scan.patient_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the owning patient can share this scan.")

    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours)

    link = ShareLink(
        token_hash=_hash_token(raw_token),
        scan_id=scan.id,
        patient_id=user.id,
        doctor_id=payload.doctor_id,
        include_original_image=payload.include_original_image,
        include_ai_summary=payload.include_ai_summary,
        expires_at=expires_at,
    )
    db.add(link)
    db.add(
        ConsentLog(
            user_id=user.id,
            consent_type="report_share_link",
            granted=True,
            target_id=payload.doctor_id or "time_limited_link",
            details_json=json.dumps({
                "scan_id": scan.id,
                "expires_in_hours": payload.expires_in_hours,
                "include_original_image": payload.include_original_image,
                "include_ai_summary": payload.include_ai_summary,
            }),
        )
    )
    db.commit()
    db.refresh(link)
    log_audit(db, "share_link.create", actor=user, resource_type="share_link", resource_id=link.id, request=request)

    return {
        "id": link.id,
        "token": raw_token,
        "share_url": f"{settings.public_base_url.rstrip('/')}/reports/{scan.id}?share={raw_token}",
        "expires_at": expires_at.isoformat(),
        "include_original_image": link.include_original_image,
        "include_ai_summary": link.include_ai_summary,
    }


@router.get("/links")
def list_my_share_links(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    links = (
        db.query(ShareLink)
        .filter(ShareLink.patient_id == user.id)
        .order_by(ShareLink.created_at.desc())
        .all()
    )
    return [
        {
            "id": l.id,
            "scan_id": l.scan_id,
            "doctor_id": l.doctor_id,
            "include_original_image": l.include_original_image,
            "include_ai_summary": l.include_ai_summary,
            "expires_at": l.expires_at.isoformat(),
            "revoked": l.revoked,
            "access_count": l.access_count,
            "created_at": l.created_at.isoformat(),
        }
        for l in links
    ]


@router.delete("/links/{link_id}")
def revoke_share_link(
    link_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    link = db.query(ShareLink).filter(ShareLink.id == link_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Share link not found.")
    if link.patient_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to revoke this link.")
    link.revoked = True
    db.commit()
    log_audit(db, "share_link.revoke", actor=user, resource_type="share_link", resource_id=link.id, request=request)
    return {"revoked": True, "id": link.id}


@router.get("/access/{raw_token}")
def access_shared_report(raw_token: str, db: Session = Depends(get_db)):
    """Resolve a time-limited token into strictly scoped, de-identified report data."""
    link = db.query(ShareLink).filter(ShareLink.token_hash == _hash_token(raw_token)).first()
    if not link or link.revoked:
        raise HTTPException(status_code=404, detail="This share link is invalid or has been revoked.")
    exp = link.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > exp:
        raise HTTPException(status_code=410, detail="This share link has expired.")

    scan = db.query(Scan).filter(Scan.id == link.scan_id).first()
    if not scan or not scan.analysis_report:
        raise HTTPException(status_code=404, detail="Shared report no longer available.")

    link.access_count += 1
    db.commit()

    rep = scan.analysis_report
    return {
        "scan_id": scan.id,
        "detected_modality": scan.detected_modality,
        "anatomical_region": scan.anatomical_region,
        "slice_count": scan.slice_count,
        "is_synthetic_example": scan.is_synthetic_example,
        "include_original_image": link.include_original_image,
        "include_ai_summary": link.include_ai_summary,
        "expires_at": exp.isoformat(),
        "simple_summary": rep.simple_summary if link.include_ai_summary else None,
        "professional_summary": rep.professional_summary if link.include_ai_summary else None,
        "model_status": rep.model_status,
        "doctor_review_status": rep.doctor_review_status,
        "doctor_final_assessment": rep.doctor_final_assessment,
    }


@router.post("/whatsapp/prepare")
def prepare_whatsapp_request(
    payload: WhatsAppPrepareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == payload.doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")

    scan_type = "Not attached"
    short_summary = "No scan attached yet — requesting general consultation."
    secure_url = None

    if payload.scan_id:
        scan = db.query(Scan).filter(Scan.id == payload.scan_id).first()
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found.")
        if not scan.is_synthetic_example and scan.patient_id != user.id:
            raise HTTPException(status_code=403, detail="Cannot share another patient's scan.")
        scan_type = f"{scan.detected_modality} ({scan.anatomical_region})"
        if scan.analysis_report:
            if scan.analysis_report.model_status == "not_configured":
                short_summary = "Preliminary model not configured on server; original scan available for independent doctor review."
            elif scan.analysis_report.model_status == "synthetic_demo":
                short_summary = "Synthetic educational workflow demo — not a real patient scan."
            else:
                short_summary = scan.analysis_report.simple_summary[:180].replace("\n", " ")

        if payload.include_share_link and payload.explicit_consent:
            raw_token = secrets.token_urlsafe(32)
            link = ShareLink(
                token_hash=_hash_token(raw_token),
                scan_id=scan.id,
                patient_id=user.id,
                doctor_id=doctor.id,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
            )
            db.add(link)
            db.commit()
            secure_url = f"{settings.public_base_url.rstrip('/')}/reports/{scan.id}?share={raw_token}"

    message = build_consultation_message(
        doctor_name=doctor.user.full_name.replace("Dr. ", ""),
        patient_name=user.full_name,
        scan_type=scan_type,
        short_summary=short_summary,
        preferred_date=payload.preferred_date or "Flexible",
        preferred_time=payload.preferred_time or "Flexible",
        secure_report_url=secure_url,
    )

    return {
        "integration_status": "configured" if settings.whatsapp_configured else "not_configured",
        "doctor_name": doctor.user.full_name,
        "doctor_whatsapp": doctor.whatsapp_number,
        "message_preview": message,
        "safe_wame_url": build_safe_wame_link(
            doctor.whatsapp_number,
            doctor.user.full_name.replace("Dr. ", ""),
            payload.preferred_date or "Flexible",
        ),
        "secure_report_url": secure_url,
        "privacy_notice": (
            "For your privacy, the quick wa.me launcher omits medical details from the URL query string. "
            "No message is sent automatically without your explicit consent."
        ),
    }


@router.post("/whatsapp/send")
def send_whatsapp_request(
    payload: WhatsAppSendRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.explicit_consent:
        raise HTTPException(
            status_code=400,
            detail="Explicit patient consent is required before sending any medical consultation request via WhatsApp.",
        )

    prepared = prepare_whatsapp_request(payload, user, db)
    result = send_whatsapp_cloud_message(
        recipient_phone=prepared.get("doctor_whatsapp") or "",
        message_text=prepared["message_preview"],
    )

    db.add(
        ConsentLog(
            user_id=user.id,
            consent_type="whatsapp_send",
            granted=True,
            target_id=payload.doctor_id,
            details_json=json.dumps({"scan_id": payload.scan_id, "api_result": result.get("status")}),
        )
    )
    db.commit()
    log_audit(db, "whatsapp.send_attempt", actor=user, resource_type="doctor", resource_id=payload.doctor_id, request=request, metadata={"status": result.get("status")})

    return {**prepared, "send_result": result}
