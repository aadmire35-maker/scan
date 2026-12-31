"""Comprehensive FastAPI + AI Modules Test Suite for MediScan AI."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

# Use isolated temp SQLite DB for tests
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["MEDISCAN_DATABASE_URL"] = f"sqlite:///{(BACKEND_DIR / 'test_mediscan.db').as_posix()}"
os.environ["MEDISCAN_UPLOAD_DIR"] = str(BACKEND_DIR / "test_secure_storage")

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from pypdf import PdfReader

from app.main import app


def _make_grayscale_test_png(width: int = 512, height: int = 512) -> bytes:
    img = Image.new("L", (width, height), 15)
    draw = ImageDraw.Draw(img)
    draw.ellipse((110, 70, 400, 430), fill=95, outline=190, width=4)
    draw.ellipse((150, 120, 240, 350), fill=40, outline=160, width=2)
    draw.ellipse((270, 120, 360, 350), fill=40, outline=160, width=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_color_photo_png() -> bytes:
    img = Image.new("RGB", (300, 300), (240, 80, 40))
    draw = ImageDraw.Draw(img)
    draw.rectangle((40, 40, 260, 260), fill=(30, 190, 90))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def run_all_tests():
    with TestClient(app) as client:
        # 1. Health & honest system status
        r = client.get("/api/system/health")
        assert r.status_code == 200 and r.json()["status"] == "ok", r.text

        r = client.get("/api/system/status")
        assert r.status_code == 200
        st = r.json()
        assert st["ai_models"]["xray_model_status"] == "not_configured"
        assert st["integrations"]["whatsapp_cloud_api"] == "not_configured"
        assert st["integrations"]["encryption_at_rest"] == "AES-256-GCM"

        # 2. Synthetic educational demo accessible
        r = client.get("/api/scans/demo/synthetic")
        assert r.status_code == 200
        demo = r.json()
        assert demo["is_synthetic_example"] is True
        assert demo["report"]["model_status"] == "synthetic_demo"

        # 3. Demo patient login
        r = client.post("/api/auth/login", json={"identifier": "patient@mediscan.demo", "password": "Patient@123"})
        assert r.status_code == 200, r.text
        pat_token = r.json()["access_token"]
        pat_headers = {"Authorization": f"Bearer {pat_token}"}

        # 4. Upload grayscale X-ray-like test image -> honest not_configured + real quality metrics
        png_bytes = _make_grayscale_test_png()
        r = client.post(
            "/api/scans/upload",
            headers=pat_headers,
            files=[("files", ("chest_xray_test.png", png_bytes, "image/png"))],
            data={"body_region_hint": "Chest / Thorax", "patient_note": "Test upload"},
        )
        assert r.status_code == 201, r.text
        uploaded = r.json()
        scan_id = uploaded["id"]
        assert uploaded["detected_modality"] == "X-ray"
        assert uploaded["report"]["model_status"] == "not_configured"
        assert uploaded["report"]["findings"] == []  # NO fabricated findings!
        assert uploaded["report"]["quality"]["metrics"]["width"] == 512

        # 5. Upload colorful non-medical image -> detected as Non-medical/Unsupported
        color_bytes = _make_color_photo_png()
        r = client.post(
            "/api/scans/upload",
            headers=pat_headers,
            files=[("files", ("vacation_photo.png", color_bytes, "image/png"))],
        )
        assert r.status_code == 201, r.text
        assert r.json()["detected_modality"] == "Non-medical/Unsupported"
        assert r.json()["report"]["model_status"] == "unsupported_image"

        # 6. Upload 3 slices -> CT series heuristic
        r = client.post(
            "/api/scans/upload",
            headers=pat_headers,
            files=[
                ("files", ("ct_001.png", png_bytes, "image/png")),
                ("files", ("ct_002.png", png_bytes, "image/png")),
                ("files", ("ct_003.png", png_bytes, "image/png")),
            ],
            data={"body_region_hint": "Chest / Thorax"},
        )
        assert r.status_code == 201, r.text
        ct_scan = r.json()
        assert ct_scan["detected_modality"] == "CT"
        assert ct_scan["slice_count"] == 3
        assert ct_scan["report"]["model_status"] == "not_configured"

        # 7. Real PDF report generation & parse verification via pypdf
        r = client.get(f"/api/scans/{scan_id}/pdf", headers=pat_headers)
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
        reader = PdfReader(io.BytesIO(r.content))
        assert len(reader.pages) >= 1
        extracted = reader.pages[0].extract_text()
        assert "MediScan AI" in extracted

        # 8. Decrypted image preview works for owner, denied for anonymous
        assert client.get(f"/api/scans/{scan_id}/image").status_code == 403
        assert client.get(f"/api/scans/{scan_id}/image", headers=pat_headers).status_code == 200

        # 9. Doctor search & recommendation
        r = client.get("/api/doctors?verified_only=true")
        assert r.status_code == 200
        doctors = r.json()
        assert len(doctors) >= 4
        doc_id = next(d["id"] for d in doctors if "Meera" in d["full_name"])

        # 10. Share link requires explicit consent & resolves validly
        r = client.post("/api/sharing/links", headers=pat_headers, json={"scan_id": scan_id, "explicit_consent": False})
        assert r.status_code == 400
        r = client.post("/api/sharing/links", headers=pat_headers, json={"scan_id": scan_id, "doctor_id": doc_id, "explicit_consent": True})
        assert r.status_code == 201, r.text
        share_token = r.json()["token"]
        link_id = r.json()["id"]
        assert client.get(f"/api/sharing/access/{share_token}").status_code == 200

        # Revoke share link -> 404
        assert client.delete(f"/api/sharing/links/{link_id}", headers=pat_headers).status_code == 200
        assert client.get(f"/api/sharing/access/{share_token}").status_code == 404

        # 11. WhatsApp prepare + send honesty check
        r = client.post(
            "/api/sharing/whatsapp/prepare",
            headers=pat_headers,
            json={"doctor_id": doc_id, "scan_id": scan_id, "preferred_date": "2027-01-05", "preferred_time": "11:00"},
        )
        assert r.status_code == 200
        wa = r.json()
        assert wa["integration_status"] == "not_configured"
        assert "Hello Dr." in wa["message_preview"]
        assert "opacity" not in (wa["safe_wame_url"] or "").lower()  # No medical info leaked in URL

        # 12. Appointment booking + Doctor login + review
        r = client.post(
            "/api/appointments",
            headers=pat_headers,
            json={
                "doctor_id": doc_id,
                "scan_id": scan_id,
                "consultation_type": "online",
                "appointment_date": "2027-01-05",
                "appointment_time": "11:00",
                "consent_share_report": True,
            },
        )
        assert r.status_code == 201, r.text
        appt = r.json()
        assert appt["appointment_code"].startswith("MS-")

        r = client.post("/api/auth/login", json={"identifier": "dr.meera@mediscan.demo", "password": "Doctor@123"})
        assert r.status_code == 200
        doc_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
        r = client.patch(f"/api/appointments/{appt['id']}/status", headers=doc_headers, json={"status": "Confirmed"})
        assert r.status_code == 200 and r.json()["status"] == "Confirmed"

        r = client.post(
            f"/api/doctors/reports/{scan_id}/review",
            headers=doc_headers,
            json={
                "observations": "Test radiograph silhouette inspected independently.",
                "final_assessment": "Synthetic test image — no clinical finding applicable.",
            },
        )
        assert r.status_code == 200 and r.json()["status"] == "reviewed"

        # 13. Admin login & RBAC check
        assert client.get("/api/admin/overview", headers=pat_headers).status_code == 403
        r = client.post("/api/auth/login", json={"identifier": "admin@mediscan.demo", "password": "Admin@123"})
        assert r.status_code == 200
        adm_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
        assert client.get("/api/admin/overview", headers=adm_headers).status_code == 200

        # 14. Hospital dashboard login
        r = client.post("/api/auth/login", json={"identifier": "hospital@apollo-demo.mediscan.demo", "password": "Hospital@123"})
        assert r.status_code == 200
        hosp_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
        assert client.get("/api/hospitals/dashboard", headers=hosp_headers).status_code == 200

        # 15. Clean up synthetic test file
        assert client.delete(f"/api/scans/{scan_id}", headers=pat_headers).status_code == 200

    print("ALL 15 END-TO-END MEDISCAN AI BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_all_tests()
