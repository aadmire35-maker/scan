"""Synthetic, de-identified seed data for local development and evaluation.

NOTE: Every seeded record is clearly synthetic/de-identified demo data.
The synthetic educational scan example is explicitly marked is_synthetic_example=True
so it is never confused with a real user upload or live AI inference.
"""

from __future__ import annotations

import io
import json
from datetime import datetime, timedelta, timezone

import numpy as np
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import (
    AnalysisReport,
    Appointment,
    DoctorProfile,
    HospitalProfile,
    Notification,
    PatientProfile,
    Scan,
    User,
)
from app.modules.image_upload import encrypt_and_store_file


def _make_synthetic_chest_placeholder_png() -> bytes:
    """Create a clearly labelled synthetic wireframe illustration PNG (NOT a real radiograph)."""
    img = Image.new("RGB", (640, 560), (14, 24, 38))
    draw = ImageDraw.Draw(img)
    # Soft thoracic silhouette graphic clearly marked as illustrative
    draw.ellipse((150, 90, 490, 470), outline=(45, 95, 130), width=3)
    draw.ellipse((190, 140, 310, 390), fill=(26, 48, 70), outline=(72, 135, 175), width=2)
    draw.ellipse((330, 140, 450, 390), fill=(26, 48, 70), outline=(72, 135, 175), width=2)
    draw.rectangle((308, 120, 332, 340), fill=(42, 74, 102), outline=(90, 150, 185), width=1)
    # Spine / ribs stylized lines
    for y in range(175, 365, 32):
        draw.arc((180, y, 315, y + 50), 170, 355, fill=(75, 125, 160), width=2)
        draw.arc((325, y, 460, y + 50), 185, 10, fill=(75, 125, 160), width=2)
    draw.rectangle((0, 0, 640, 46), fill=(180, 83, 9))
    draw.text((22, 16), "SYNTHETIC ILLUSTRATION ONLY — NOT A REAL MEDICAL X-RAY", fill=(255, 255, 255))
    draw.rectangle((0, 514, 640, 560), fill=(15, 38, 60))
    draw.text((24, 530), "MediScan AI Educational Example | For Workflow Demonstration Only", fill=(186, 230, 253))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def seed_database(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Admin
    admin = User(
        email="admin@mediscan.demo",
        mobile="9000000001",
        full_name="MediScan Platform Admin",
        password_hash=hash_password("Admin@123"),
        role="admin",
        email_verified=True,
    )
    db.add(admin)

    # 2. Hospitals / Diagnostic Centres
    hosp_user_1 = User(
        email="hospital@apollo-demo.mediscan.demo",
        mobile="9000000010",
        full_name="Metro Heart & Imaging Centre",
        password_hash=hash_password("Hospital@123"),
        role="hospital",
        email_verified=True,
    )
    hosp_user_2 = User(
        email="diagnostics@clearscan-demo.mediscan.demo",
        mobile="9000000011",
        full_name="ClearScan Advanced Diagnostics",
        password_hash=hash_password("Hospital@123"),
        role="hospital",
        email_verified=True,
    )
    db.add_all([hosp_user_1, hosp_user_2])
    db.flush()

    hosp_1 = HospitalProfile(
        user_id=hosp_user_1.id,
        name="Metro Heart & Imaging Centre",
        registration_number="DEMO-HOSP-KA-2024-001",
        facility_type="Hospital",
        city="Bengaluru",
        address="100 Feet Road, Indiranagar, Bengaluru (Demo Address)",
        phone="+91-80-4000-0101",
        email="hospital@apollo-demo.mediscan.demo",
        accreditation="NABH (Synthetic Demo)",
        is_verified=True,
        available_slots_json=json.dumps([
            {"day": "Mon–Fri", "slots": ["09:30", "11:00", "14:00", "16:30"]},
            {"day": "Saturday", "slots": ["10:00", "12:00"]},
        ]),
    )
    hosp_2 = HospitalProfile(
        user_id=hosp_user_2.id,
        name="ClearScan Advanced Diagnostics",
        registration_number="DEMO-DIAG-MH-2024-002",
        facility_type="Diagnostic Centre",
        city="Mumbai",
        address="Bandra West, Mumbai (Demo Address)",
        phone="+91-22-4000-0202",
        email="diagnostics@clearscan-demo.mediscan.demo",
        accreditation="NABL (Synthetic Demo)",
        is_verified=True,
        available_slots_json=json.dumps([
            {"day": "Mon–Sat", "slots": ["08:30", "10:30", "15:00", "18:00"]},
        ]),
    )
    db.add_all([hosp_1, hosp_2])
    db.flush()

    # 3. Doctors (4 verified + 1 pending verification)
    doctors_seed = [
        {
            "email": "dr.meera@mediscan.demo",
            "mobile": "9800000101",
            "name": "Meera Nair",
            "specialization": "Radiologist",
            "qualifications": "MBBS, MD (Radiodiagnosis), FRCR",
            "reg": "DEMO-KMC-44210",
            "exp": 12,
            "hospital_id": hosp_1.id,
            "hospital_name": hosp_1.name,
            "city": "Bengaluru",
            "fee": 800,
            "online": True,
            "offline": True,
            "whatsapp": "+919800000101",
            "status": "verified",
            "bio": "Senior diagnostic radiologist specializing in thoracic X-ray and CT imaging review (synthetic demo profile).",
        },
        {
            "email": "dr.arjun@mediscan.demo",
            "mobile": "9800000102",
            "name": "Arjun Deshmukh",
            "specialization": "Pulmonologist",
            "qualifications": "MBBS, MD (Pulmonary Medicine)",
            "reg": "DEMO-MMC-55320",
            "exp": 10,
            "hospital_id": hosp_2.id,
            "hospital_name": hosp_2.name,
            "city": "Mumbai",
            "fee": 900,
            "online": True,
            "offline": True,
            "whatsapp": "+919800000102",
            "status": "verified",
            "bio": "Respiratory medicine consultant experienced in reviewing chest radiographs and HRCT thorax scans (synthetic demo profile).",
        },
        {
            "email": "dr.kavita@mediscan.demo",
            "mobile": "9800000103",
            "name": "Kavita Rao",
            "specialization": "Orthopaedic Specialist",
            "qualifications": "MBBS, MS (Orthopaedics)",
            "reg": "DEMO-DMC-61204",
            "exp": 9,
            "hospital_id": hosp_1.id,
            "hospital_name": hosp_1.name,
            "city": "Delhi",
            "fee": 700,
            "online": True,
            "offline": True,
            "whatsapp": "+919800000103",
            "status": "verified",
            "bio": "Musculoskeletal trauma and spine specialist reviewing bone X-rays and CT reconstructions (synthetic demo profile).",
        },
        {
            "email": "dr.siddharth@mediscan.demo",
            "mobile": "9800000104",
            "name": "Siddharth Menon",
            "specialization": "Neurologist",
            "qualifications": "MBBS, MD, DM (Neurology)",
            "reg": "DEMO-TNMC-72891",
            "exp": 14,
            "hospital_id": hosp_2.id,
            "hospital_name": hosp_2.name,
            "city": "Chennai",
            "fee": 1100,
            "online": True,
            "offline": False,
            "whatsapp": "+919800000104",
            "status": "verified",
            "bio": "Neurologist focusing on neuroimaging correlation for head CT and stroke evaluation (synthetic demo profile).",
        },
        {
            "email": "dr.rohan@mediscan.demo",
            "mobile": "9800000105",
            "name": "Rohan Kulkarni",
            "specialization": "General Physician",
            "qualifications": "MBBS, MD (Internal Medicine)",
            "reg": "DEMO-MMC-88901",
            "exp": 5,
            "hospital_id": hosp_1.id,
            "hospital_name": hosp_1.name,
            "city": "Pune",
            "fee": 500,
            "online": True,
            "offline": True,
            "whatsapp": "+919800000105",
            "status": "pending",
            "bio": "Internal medicine physician pending administrator credential verification (synthetic demo profile).",
        },
    ]

    doctor_profiles = []
    for ds in doctors_seed:
        du = User(
            email=ds["email"],
            mobile=ds["mobile"],
            full_name=f"Dr. {ds['name']}",
            password_hash=hash_password("Doctor@123"),
            role="doctor",
            email_verified=True,
        )
        db.add(du)
        db.flush()
        dp = DoctorProfile(
            user_id=du.id,
            hospital_id=ds["hospital_id"],
            specialization=ds["specialization"],
            qualifications=ds["qualifications"],
            registration_number=ds["reg"],
            verification_doc_ref=f"demo_license_{ds['reg']}.pdf",
            experience_years=ds["exp"],
            hospital_name=ds["hospital_name"],
            city=ds["city"],
            consultation_fee=ds["fee"],
            online_consultation=ds["online"],
            offline_consultation=ds["offline"],
            languages="English, Hindi",
            bio=ds["bio"],
            phone=ds["whatsapp"],
            whatsapp_number=ds["whatsapp"],
            verification_status=ds["status"],
            verified_at=now if ds["status"] == "verified" else None,
            availability_json=json.dumps([
                {"day": "Monday", "slots": ["09:30", "11:00", "15:00", "17:00"]},
                {"day": "Tuesday", "slots": ["10:00", "12:00", "16:00"]},
                {"day": "Wednesday", "slots": ["09:30", "11:30", "14:30", "18:00"]},
                {"day": "Thursday", "slots": ["10:00", "13:00", "16:30"]},
                {"day": "Friday", "slots": ["09:30", "11:00", "15:30"]},
                {"day": "Saturday", "slots": ["10:00", "12:30"]},
            ]),
        )
        db.add(dp)
        doctor_profiles.append(dp)
    db.flush()

    # 4. Demo Patient
    patient = User(
        email="patient@mediscan.demo",
        mobile="9876543210",
        full_name="Ananya Sharma (Demo)",
        password_hash=hash_password("Patient@123"),
        role="patient",
        email_verified=True,
    )
    db.add(patient)
    db.flush()
    db.add(
        PatientProfile(
            user_id=patient.id,
            date_of_birth="1992-04-18",
            sex="Female",
            city="Bengaluru",
            blood_group="O+",
            emergency_contact="+91-9876500000 (Demo)",
            medical_history_json=json.dumps({
                "allergies": ["None reported (demo)"],
                "conditions": ["Mild seasonal asthma (synthetic demo)"],
                "previous_surgeries": [],
            }),
            privacy_allow_ai_training=False,
            privacy_default_deidentify=True,
        )
    )

    # 5. Clearly labelled synthetic educational scan example
    png_bytes = _make_synthetic_chest_placeholder_png()
    scan_id = "demo-synthetic-cxr-001"
    enc_path, iv_hex, tag_hex = encrypt_and_store_file(png_bytes, scan_id, 0)

    demo_scan = Scan(
        id=scan_id,
        patient_id=patient.id,
        series_id="SER-SYNTHETIC-DEMO-01",
        slice_count=1,
        is_synthetic_example=True,
        original_filename="synthetic_educational_chest_workflow_demo.png",
        file_ext=".png",
        mime_type="image/png",
        file_size_bytes=len(png_bytes),
        encrypted_storage_path=enc_path,
        storage_iv_hex=iv_hex,
        storage_tag_hex=tag_hex,
        files_manifest_json=json.dumps([{
            "index": 0,
            "filename": "synthetic_educational_chest_workflow_demo.png",
            "encrypted_storage_path": enc_path,
            "iv_hex": iv_hex,
            "tag_hex": tag_hex,
            "size_bytes": len(png_bytes),
        }]),
        patient_note="Synthetic educational example demonstrating the MediScan AI workflow and report structure.",
        body_region_hint="Chest / Thorax",
        detected_modality="X-ray",
        modality_confidence=None,
        modality_source="Synthetic educational example (NOT a live model classification)",
        anatomical_region="Chest / Thorax",
        dicom_metadata_json=json.dumps({
            "note": "No DICOM tags — synthetic illustrative PNG generated for workflow demo.",
            "privacy_stripped_tags": ["PatientName", "PatientID", "PatientBirthDate"],
        }),
        status="processed",
    )
    db.add(demo_scan)
    db.flush()

    demo_report = AnalysisReport(
        scan_id=demo_scan.id,
        patient_id=patient.id,
        is_synthetic_example=True,
        model_status="synthetic_demo",
        model_name="Workflow Demo (No Live Diagnostic Model Run)",
        model_version="demo-1.0",
        urgency_level="routine",
        quality_json=json.dumps({
            "status": "good",
            "suitable_for_ai_analysis": False,
            "assessment_type": "Synthetic Demo Placeholder",
            "metrics": {"width": 640, "height": 560, "slice_count": 1},
            "issues": ["This is a synthetic wireframe illustration, not a real X-ray radiograph."],
            "note": "Real uploaded scans run OpenCV technical quality analysis automatically.",
        }),
        findings_json=json.dumps([]),
        limitations_json=json.dumps([
            "SYNTHETIC EDUCATIONAL EXAMPLE: Created purely to demonstrate the MediScan AI report viewer, PDF export, and doctor sharing workflow.",
            "No diagnostic AI predictions or fake confidence scores are fabricated here.",
            "Real clinical diagnosis always requires an independent qualified physician or radiologist reviewing the original scan.",
        ]),
        uncertainty_json=json.dumps({
            "model_status": "synthetic_demo",
            "calibration_status": "not_applicable",
            "requires_clinician_review": True,
            "urgency_level": "routine",
        }),
        recommended_specialties_json=json.dumps([
            {"specialty": "Pulmonologist", "reason": "Relevant for chest imaging concerns.", "priority": "primary"},
            {"specialty": "Radiologist", "reason": "Independently reviews original X-ray and CT scans.", "priority": "primary"},
            {"specialty": "General Physician", "reason": "General evaluation and specialist referrals.", "priority": "secondary"},
        ]),
        simple_summary=(
            "[SYNTHETIC EDUCATIONAL EXAMPLE — NOT A REAL SCAN]\n\n"
            "This sample record illustrates how MediScan AI organizes a medical scan report. "
            "In real use, once you upload your own X-ray or CT scan, the system inspects image quality, "
            "checks modality metadata, safely stores the encrypted file, and helps you share it with a verified doctor. "
            "When validated clinical AI model weights are not configured on the server, MediScan AI clearly reports "
            "'Model Not Configured' instead of inventing medical findings."
        ),
        professional_summary=(
            "[SYNTHETIC EDUCATIONAL EXAMPLE]\n"
            "Patient Reference: Ananya Sharma (Demo)\n"
            "Modality: X-ray (Illustrative Placeholder) | Region: Chest / Thorax\n"
            "AI Model Status: synthetic_demo — no real inference executed.\n"
            "Clinical Review Status: PENDING DOCTOR REVIEW."
        ),
        recommended_next_steps_json=json.dumps([
            "Try uploading a test PNG/JPEG/DICOM/PDF file on the Upload Scan page to see real technical quality analysis.",
            "Explore Find Doctors to filter verified specialists by city, fee, and consultation mode.",
            "Try the consent-gated WhatsApp consultation request composer and appointment booking flow.",
        ]),
        doctor_review_status="pending_review",
    )
    db.add(demo_report)

    # 6. Sample Appointment
    tomorrow = (now + timedelta(days=1)).strftime("%Y-%m-%d")
    db.add(
        Appointment(
            appointment_code="MS-2026-DEMO01",
            patient_id=patient.id,
            doctor_id=doctor_profiles[0].id,
            hospital_id=hosp_1.id,
            scan_id=demo_scan.id,
            consultation_type="online",
            appointment_date=tomorrow,
            appointment_time="11:00",
            status="Confirmed",
            patient_notes="Demo appointment to preview the MediScan AI workflow.",
            consent_share_report=True,
            whatsapp_requested=False,
        )
    )

    # 7. Notifications
    db.add_all([
        Notification(
            user_id=patient.id,
            title="Welcome to MediScan AI",
            message="Explore the synthetic demo report or upload your own scan to inspect technical quality and connect with verified doctors.",
            category="system",
        ),
        Notification(
            user_id=patient.id,
            title="Appointment Confirmed (Demo)",
            message=f"Appointment MS-2026-DEMO01 with Dr. Meera Nair is confirmed for {tomorrow} at 11:00.",
            category="appointment",
        ),
        Notification(
            user_id=doctor_profiles[0].user_id,
            title="New Shared Report Request (Demo)",
            message="Ananya Sharma (Demo) shared a synthetic demo workflow report with appointment MS-2026-DEMO01.",
            category="report",
        ),
        Notification(
            user_id=admin.id,
            title="Doctor Verification Pending",
            message="Dr. Rohan Kulkarni (General Physician) is awaiting credential verification.",
            category="verification",
        ),
    ])

    db.commit()
