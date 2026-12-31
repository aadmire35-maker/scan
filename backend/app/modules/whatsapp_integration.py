"""Module 10: Official WhatsApp Business Cloud API Integration & Safe Message Builder.

PRIVACY & COMPLIANCE RULES:
- Never sends medical records automatically without explicit patient consent.
- Never embeds sensitive patient medical data or raw scan URLs in public/unprotected URLs.
- Uses the official Meta Graph API (Cloud API) when configured via env vars.
- When unconfigured, clearly reports 'not_configured' and builds a safe user-initiated
  preview + optional deep link without exposing private details in the URL query string.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional
from urllib.parse import quote

import requests

from app.config import settings


def normalize_phone_e164(phone: Optional[str]) -> str:
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        return "91" + digits  # Default India country code when 10 digits
    return digits


def build_consultation_message(
    doctor_name: str,
    patient_name: str,
    scan_type: str,
    short_summary: str,
    preferred_date: str = "Flexible",
    preferred_time: str = "Flexible",
    secure_report_url: Optional[str] = None,
) -> str:
    """Build the patient-approved consultation request message."""
    lines = [
        f"Hello Dr. {doctor_name},",
        "",
        "I would like to request a medical consultation.",
        "",
        "I have uploaded my medical imaging report through MediScan AI.",
        "",
        f"Scan Type: {scan_type}",
        f"AI Preliminary Summary: {short_summary}",
        f"Patient Name: {patient_name}",
        f"Preferred Appointment Date: {preferred_date}",
        f"Preferred Time: {preferred_time}",
    ]
    if secure_report_url:
        lines.extend(
            [
                "",
                f"Time-Limited Secure Report Link (expires automatically): {secure_report_url}",
            ]
        )
    lines.extend(
        [
            "",
            "Please let me know your availability.",
            "",
            "Thank you.",
        ]
    )
    return "\n".join(lines)


def build_safe_wame_link(doctor_whatsapp: Optional[str], doctor_name: str, preferred_date: str) -> Optional[str]:
    """
    Build a wa.me consultation request link WITHOUT placing sensitive medical data or
    diagnosis details in the URL query string (safe against link previews / browser logs).
    """
    digits = normalize_phone_e164(doctor_whatsapp)
    if not digits:
        return None
    safe_text = (
        f"Hello Dr. {doctor_name}, I would like to request a consultation via MediScan AI "
        f"(preferred date: {preferred_date}). I will share my secure report link directly once confirmed."
    )
    return f"https://wa.me/{digits}?text={quote(safe_text)}"


def send_whatsapp_cloud_message(
    recipient_phone: str,
    message_text: str,
    use_template: bool = False,
    template_params: Optional[list[str]] = None,
) -> Dict[str, Any]:
    """Send via official Meta WhatsApp Business Cloud API when configured."""
    digits = normalize_phone_e164(recipient_phone)
    if not digits:
        return {
            "status": "error",
            "integration_status": "configured" if settings.whatsapp_configured else "not_configured",
            "message": "Doctor WhatsApp number is missing or invalid.",
        }

    if not settings.whatsapp_configured:
        return {
            "status": "not_configured",
            "integration_status": "not_configured",
            "message": (
                "Official WhatsApp Business Cloud API credentials are not configured on this server. "
                "No automated message was sent. Copy the consented message below or open the privacy-safe WhatsApp launcher."
            ),
        }

    url = (
        f"https://graph.facebook.com/{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}/messages"
    )
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }

    if use_template:
        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "to": digits,
            "type": "template",
            "template": {
                "name": settings.whatsapp_template_name,
                "language": {"code": settings.whatsapp_template_lang},
                "components": [
                    {
                        "type": "body",
                        "parameters": [{"type": "text", "text": p} for p in (template_params or [])],
                    }
                ],
            },
        }
    else:
        payload = {
            "messaging_product": "whatsapp",
            "to": digits,
            "type": "text",
            "text": {"preview_url": False, "body": message_text},
        }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        if resp.status_code in (200, 201):
            return {
                "status": "sent",
                "integration_status": "configured",
                "provider_response": resp.json(),
            }
        return {
            "status": "provider_error",
            "integration_status": "configured",
            "http_status": resp.status_code,
            "message": resp.text[:400],
        }
    except Exception as exc:
        return {
            "status": "network_error",
            "integration_status": "configured",
            "message": str(exc),
        }
