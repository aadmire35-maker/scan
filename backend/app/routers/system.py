"""Public health, honest AI/integration status & Contact Us routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import ContactMessage
from app.schemas import ContactCreate

router = APIRouter(prefix="/api/system", tags=["System"])


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.env,
    }


@router.get("/status")
def service_status():
    """Honest runtime status of AI models and external integrations."""
    return {
        "app_name": settings.app_name,
        "ai_models": {
            "real_models_enabled": settings.enable_real_models,
            "xray_model_status": (
                "configured"
                if (settings.enable_real_models and settings.xray_model_path)
                else "not_configured"
            ),
            "xray_model_name": settings.xray_model_name if settings.xray_model_path else "Unconfigured",
            "ct_model_status": (
                "configured"
                if (settings.enable_real_models and settings.ct_model_path)
                else "not_configured"
            ),
            "ct_model_name": settings.ct_model_name if settings.ct_model_path else "Unconfigured",
            "honesty_policy": (
                "When validated model weights are not loaded, MediScan AI performs real file validation, "
                "safe DICOM metadata extraction, and OpenCV technical quality metrics, and explicitly reports "
                "'not_configured' instead of fabricating diagnostic findings."
            ),
        },
        "integrations": {
            "whatsapp_cloud_api": "configured" if settings.whatsapp_configured else "not_configured",
            "smtp_email": "configured" if settings.smtp_enabled else "not_configured",
            "encryption_at_rest": "AES-256-GCM",
            "pdf_export": "active_builtin",
        },
        "medical_disclaimer": (
            "MediScan AI is a clinical decision-support and patient education platform. "
            "It is NOT an autonomous diagnostic replacement for a qualified medical professional."
        ),
    }


@router.post("/contact", status_code=status.HTTP_201_CREATED)
def submit_contact_message(payload: ContactCreate, db: Session = Depends(get_db)):
    msg = ContactMessage(
        name=payload.name.strip(),
        email=payload.email.strip(),
        phone=(payload.phone or "").strip() or None,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "received": True,
        "message": "Thank you for contacting MediScan AI. Our support team will follow up shortly.",
    }
