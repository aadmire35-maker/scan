"""Medical image upload, analysis pipeline, secure preview & PDF report download routes."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_optional_user, log_audit
from app.database import get_db
from app.models import AnalysisReport, Appointment, DoctorProfile, Notification, Scan, ShareLink, User
from app.modules.anatomy_classifier import classify_anatomical_region
from app.modules.ct_analyzer import analyze_ct
from app.modules.doctor_recommender import recommend_specialties
from app.modules.findings_uncertainty import evaluate_findings_and_safety
from app.modules.image_quality import assess_image_quality
from app.modules.image_upload import (
    ALLOWED_DICOM_EXTS,
    decrypt_stored_file,
    encrypt_and_store_file,
    extract_dicom_metadata_safe,
    extract_pdf_preview_and_text,
    make_series_id,
    render_preview_image_bytes,
    validate_upload_file,
)
from app.modules.modality_classifier import classify_modality
from app.modules.report_generator import generate_medical_report_pdf
from app.modules.summary_generator import generate_summaries
from app.modules.xray_analyzer import analyze_xray

router = APIRouter(prefix="/api/scans", tags=["Medical Scans & AI Analysis"])


def _can_access_scan(scan: Scan, user: Optional[User], db: Session) -> bool:
    if scan.is_synthetic_example:
        return True
    if not user:
        return False
    if user.role == "admin":
        return True
    if scan.patient_id == user.id:
        return True
    if user.role == "doctor" and user.doctor_profile:
        # Doctor may access only if patient explicitly consented via appointment or active share link
        shared_appt = (
            db.query(Appointment)
            .filter(
                Appointment.scan_id == scan.id,
                Appointment.doctor_id == user.doctor_profile.id,
                Appointment.consent_share_report == True,
            )
            .first()
        )
        if shared_appt:
            return True
        shared_link = (
            db.query(ShareLink)
            .filter(
                ShareLink.scan_id == scan.id,
                ShareLink.doctor_id == user.doctor_profile.id,
                ShareLink.revoked == False,
            )
            .first()
        )
        if shared_link:
            return True
    return False


def serialize_scan_with_report(scan: Scan, db: Session, include_patient_name: bool = True) -> dict:
    report = scan.analysis_report
    patient = db.query(User).filter(User.id == scan.patient_id).first()
    reviewed_by = None
    if report and report.reviewed_by_doctor_id:
        dp = db.query(DoctorProfile).filter(DoctorProfile.id == report.reviewed_by_doctor_id).first()
        if dp and dp.user:
            reviewed_by = {"id": dp.id, "name": dp.user.full_name, "specialization": dp.specialization}

    return {
        "id": scan.id,
        "patient_id": scan.patient_id,
        "patient_name": patient.full_name if (patient and include_patient_name) else "Patient (De-identified)",
        "series_id": scan.series_id,
        "slice_count": scan.slice_count,
        "is_synthetic_example": scan.is_synthetic_example,
        "original_filename": scan.original_filename,
        "file_ext": scan.file_ext,
        "mime_type": scan.mime_type,
        "file_size_bytes": scan.file_size_bytes,
        "patient_note": scan.patient_note,
        "detected_modality": scan.detected_modality,
        "modality_confidence": scan.modality_confidence,
        "modality_source": scan.modality_source,
        "anatomical_region": scan.anatomical_region,
        "dicom_metadata": json.loads(scan.dicom_metadata_json or "{}"),
        "status": scan.status,
        "created_at": scan.created_at.isoformat() if scan.created_at else None,
        "image_preview_url": f"/api/scans/{scan.id}/image",
        "pdf_report_url": f"/api/scans/{scan.id}/pdf",
        "report": (
            {
                "id": report.id,
                "model_status": report.model_status,
                "model_name": report.model_name,
                "model_version": report.model_version,
                "urgency_level": report.urgency_level,
                "quality": json.loads(report.quality_json or "{}"),
                "findings": json.loads(report.findings_json or "[]"),
                "limitations": json.loads(report.limitations_json or "[]"),
                "uncertainty": json.loads(report.uncertainty_json or "{}"),
                "recommended_specialties": json.loads(report.recommended_specialties_json or "[]"),
                "simple_summary": report.simple_summary,
                "professional_summary": report.professional_summary,
                "recommended_next_steps": json.loads(report.recommended_next_steps_json or "[]"),
                "doctor_review_status": report.doctor_review_status,
                "reviewed_by": reviewed_by,
                "doctor_observations": report.doctor_observations,
                "doctor_final_assessment": report.doctor_final_assessment,
                "doctor_reviewed_at": report.doctor_reviewed_at.isoformat() if report.doctor_reviewed_at else None,
                "created_at": report.created_at.isoformat() if report.created_at else None,
            }
            if report
            else None
        ),
    }


@router.get("/demo/synthetic")
def get_synthetic_demo_scan(db: Session = Depends(get_db)):
    """Publicly accessible synthetic educational workflow example (clearly labelled)."""
    scan = db.query(Scan).filter(Scan.is_synthetic_example == True).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Synthetic demo example not found.")
    return serialize_scan_with_report(scan, db, include_patient_name=False)


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_analyze_scan(
    request: Request,
    files: List[UploadFile] = File(...),
    body_region_hint: Optional[str] = Form(default="auto"),
    patient_note: Optional[str] = Form(default=""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="Please upload at least one medical image file.")
    if len(files) > 60:
        raise HTTPException(status_code=400, detail="Maximum 60 slices per CT series upload in this build.")

    scan_id = str(uuid.uuid4())
    validated_files = []
    primary_bytes: Optional[bytes] = None
    primary_meta: dict = {}
    pdf_info: Optional[dict] = None
    dicom_meta: dict = {}
    total_size = 0

    for idx, upload in enumerate(files):
        raw = await upload.read()
        try:
            meta = validate_upload_file(upload.filename or f"slice_{idx}.bin", raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        total_size += meta["size_bytes"]
        fm_dicom = {}
        if meta["ext"] in ALLOWED_DICOM_EXTS:
            fm_dicom = extract_dicom_metadata_safe(raw)
        elif meta["ext"] == ".pdf" and idx == 0:
            pdf_info = extract_pdf_preview_and_text(raw)

        enc_path, iv_hex, tag_hex = encrypt_and_store_file(raw, scan_id, idx)
        validated_files.append(
            {
                "index": idx,
                "filename": meta["safe_filename"],
                "ext": meta["ext"],
                "mime_type": meta["mime_type"],
                "size_bytes": meta["size_bytes"],
                "sha256": meta["sha256"],
                "dicom_metadata": fm_dicom,
                "encrypted_storage_path": enc_path,
                "iv_hex": iv_hex,
                "tag_hex": tag_hex,
            }
        )
        if idx == 0:
            primary_bytes = raw
            primary_meta = meta
            dicom_meta = fm_dicom

    slice_count = len(validated_files)
    series_id = make_series_id(validated_files)

    # Module 2: Modality Classification
    mod_result = classify_modality(
        ext=primary_meta["ext"],
        file_bytes=primary_bytes,
        dicom_metadata=dicom_meta,
        pdf_info=pdf_info,
        slice_count=slice_count,
        filename=primary_meta["safe_filename"],
    )
    detected_modality = mod_result["modality"]

    # Module 3: Technical Image Quality Assessment (OpenCV / NumPy)
    quality_result = assess_image_quality(
        file_bytes=primary_bytes,
        ext=primary_meta["ext"],
        dicom_metadata=dicom_meta,
        slice_count=slice_count,
    )

    # Module 4: Anatomical Region Classification
    anatomy_result = classify_anatomical_region(
        dicom_metadata=dicom_meta,
        filename=primary_meta["safe_filename"],
        body_region_hint=body_region_hint,
        pdf_text=(pdf_info or {}).get("text_preview", ""),
    )
    region = anatomy_result["region"]

    # Modules 5 & 6: Separate Modality-Specific Analysis Pipelines
    if detected_modality == "X-ray":
        model_result = analyze_xray(primary_bytes, region, quality_result)
    elif detected_modality == "CT":
        model_result = analyze_ct(slice_count, region, quality_result, dicom_meta)
    else:
        model_result = {
            "model_status": "unsupported_image",
            "model_name": "No Applicable Model",
            "model_version": None,
            "findings": [],
            "message": f"Detected modality '{detected_modality}' is not supported for automated X-ray/CT analysis.",
        }

    # Module 7: Uncertainty, Calibration, Limitations & Urgency Escalation
    safety_result = evaluate_findings_and_safety(
        modality=detected_modality,
        model_result=model_result,
        quality_result=quality_result,
        modality_warnings=mod_result.get("warnings", []),
        slice_count=slice_count,
    )

    # Module 8: Simple & Professional Summaries
    summaries = generate_summaries(
        patient_name=user.full_name,
        modality=detected_modality,
        anatomical_region=region,
        quality_result=quality_result,
        model_result=model_result,
        safety_result=safety_result,
        dicom_metadata=dicom_meta,
        slice_count=slice_count,
        is_synthetic_example=False,
    )

    # Module 9: Doctor Specialty Recommendations
    specialties = recommend_specialties(
        modality=detected_modality,
        anatomical_region=region,
        patient_note=patient_note or "",
    )

    # Persist Scan & Report
    manifest_for_db = [
        {k: v for k, v in f.items() if k != "dicom_metadata"} for f in validated_files
    ]
    scan = Scan(
        id=scan_id,
        patient_id=user.id,
        series_id=series_id,
        slice_count=slice_count,
        is_synthetic_example=False,
        original_filename=primary_meta["safe_filename"],
        file_ext=primary_meta["ext"],
        mime_type=primary_meta["mime_type"],
        file_size_bytes=total_size,
        encrypted_storage_path=validated_files[0]["encrypted_storage_path"],
        storage_iv_hex=validated_files[0]["iv_hex"],
        storage_tag_hex=validated_files[0]["tag_hex"],
        files_manifest_json=json.dumps(manifest_for_db),
        patient_note=(patient_note or "").strip() or None,
        body_region_hint=body_region_hint,
        detected_modality=detected_modality,
        modality_confidence=mod_result.get("confidence"),
        modality_source=mod_result.get("source", ""),
        anatomical_region=region,
        dicom_metadata_json=json.dumps({**dicom_meta, **({"pdf_info": pdf_info} if pdf_info else {})}),
        status="processed",
    )
    db.add(scan)
    db.flush()

    report = AnalysisReport(
        scan_id=scan.id,
        patient_id=user.id,
        is_synthetic_example=False,
        model_status=model_result["model_status"],
        model_name=model_result["model_name"],
        model_version=model_result.get("model_version"),
        urgency_level=safety_result["urgency_level"],
        quality_json=json.dumps(quality_result),
        findings_json=json.dumps(safety_result["findings"]),
        limitations_json=json.dumps(safety_result["limitations"]),
        uncertainty_json=json.dumps(safety_result["uncertainty"]),
        recommended_specialties_json=json.dumps(specialties),
        simple_summary=summaries["simple_summary"],
        professional_summary=summaries["professional_summary"],
        recommended_next_steps_json=json.dumps(summaries["recommended_next_steps"]),
        doctor_review_status="pending_review",
    )
    db.add(report)
    db.add(
        Notification(
            user_id=user.id,
            title=f"Scan Processed ({detected_modality})",
            message=(
                f"Your upload '{primary_meta['safe_filename']}' ({slice_count} file(s)) was encrypted and processed. "
                f"Model status: {model_result['model_status'].replace('_', ' ')}. Remember to consult a verified doctor."
            ),
            category="report",
        )
    )
    db.commit()
    db.refresh(scan)

    log_audit(
        db,
        "scan.upload",
        actor=user,
        resource_type="scan",
        resource_id=scan.id,
        request=request,
        metadata={"modality": detected_modality, "slices": slice_count, "model_status": model_result["model_status"]},
    )
    return serialize_scan_with_report(scan, db)


@router.get("")
def list_scans(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "admin":
        scans = db.query(Scan).order_by(Scan.created_at.desc()).all()
    elif user.role == "doctor" and user.doctor_profile:
        appt_scan_ids = [
            a.scan_id
            for a in db.query(Appointment)
            .filter(
                Appointment.doctor_id == user.doctor_profile.id,
                Appointment.consent_share_report == True,
                Appointment.scan_id.isnot(None),
            )
            .all()
        ]
        link_scan_ids = [
            s.scan_id
            for s in db.query(ShareLink)
            .filter(
                ShareLink.doctor_id == user.doctor_profile.id,
                ShareLink.revoked == False,
            )
            .all()
        ]
        ids = set(appt_scan_ids + link_scan_ids)
        scans = db.query(Scan).filter(Scan.id.in_(ids)).order_by(Scan.created_at.desc()).all() if ids else []
    else:
        scans = db.query(Scan).filter(Scan.patient_id == user.id).order_by(Scan.created_at.desc()).all()

    return [serialize_scan_with_report(s, db) for s in scans]


@router.get("/{scan_id}")
def get_scan(scan_id: str, user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")
    if not _can_access_scan(scan, user, db):
        raise HTTPException(status_code=403, detail="You do not have permission to view this medical scan.")
    return serialize_scan_with_report(scan, db)


@router.get("/{scan_id}/image")
def get_scan_image(
    scan_id: str,
    token: Optional[str] = None,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Serve decrypted original medical image with RBAC check (supports query token for <img> tags)."""
    from app.auth import decode_access_token

    effective_user = user
    if not effective_user and token:
        try:
            payload = decode_access_token(token)
            effective_user = db.query(User).filter(User.id == payload.get("sub")).first()
        except HTTPException:
            effective_user = None

    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")
    if not _can_access_scan(scan, effective_user, db):
        raise HTTPException(status_code=403, detail="Access denied to medical image.")

    try:
        raw = decrypt_stored_file(scan.encrypted_storage_path, scan.storage_iv_hex, scan.storage_tag_hex)
    except Exception:
        raise HTTPException(status_code=404, detail="Encrypted scan file could not be loaded.")

    preview = render_preview_image_bytes(raw, scan.file_ext)
    if not preview:
        raise HTTPException(status_code=415, detail="No browser-renderable preview available for this format.")
    img_bytes, media_type = preview
    return Response(content=img_bytes, media_type=media_type, headers={"Cache-Control": "private, max-age=300"})


@router.get("/{scan_id}/pdf")
def download_scan_pdf(
    scan_id: str,
    request: Request,
    token: Optional[str] = None,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    from app.auth import decode_access_token

    effective_user = user
    if not effective_user and token:
        try:
            payload = decode_access_token(token)
            effective_user = db.query(User).filter(User.id == payload.get("sub")).first()
        except HTTPException:
            effective_user = None

    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan or not scan.analysis_report:
        raise HTTPException(status_code=404, detail="Report not found.")
    if not _can_access_scan(scan, effective_user, db):
        raise HTTPException(status_code=403, detail="Access denied to medical report PDF.")

    data = serialize_scan_with_report(scan, db)
    report = data["report"]
    pdf_bytes = generate_medical_report_pdf(
        {
            "report_id": report["id"],
            "scan_id": scan.id,
            "patient_name": data["patient_name"],
            "original_filename": scan.original_filename,
            "detected_modality": scan.detected_modality,
            "anatomical_region": scan.anatomical_region,
            "slice_count": scan.slice_count,
            "is_synthetic_example": scan.is_synthetic_example,
            "quality": report["quality"],
            "model_status": report["model_status"],
            "model_name": report["model_name"],
            "urgency_level": report["urgency_level"],
            "findings": report["findings"],
            "simple_summary": report["simple_summary"],
            "professional_summary": report["professional_summary"],
            "limitations": report["limitations"],
            "recommended_next_steps": report["recommended_next_steps"],
            "doctor_review_status": report["doctor_review_status"],
            "doctor_observations": report["doctor_observations"],
            "doctor_final_assessment": report["doctor_final_assessment"],
        }
    )
    log_audit(db, "report.pdf_download", actor=effective_user, resource_type="scan", resource_id=scan.id, request=request)
    filename = f"MediScan_Report_{scan.id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{scan_id}")
def delete_scan(scan_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")
    if scan.is_synthetic_example:
        raise HTTPException(status_code=400, detail="The built-in synthetic educational demo cannot be deleted.")
    if scan.patient_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the owning patient or an admin can delete this scan.")

    # Remove encrypted files from disk
    try:
        for item in json.loads(scan.files_manifest_json or "[]"):
            p = Path(item.get("encrypted_storage_path", ""))
            if p.exists():
                p.unlink()
    except Exception:
        pass

    if scan.analysis_report:
        db.delete(scan.analysis_report)
    db.query(ShareLink).filter(ShareLink.scan_id == scan.id).delete()
    db.delete(scan)
    db.commit()
    log_audit(db, "scan.delete", actor=user, resource_type="scan", resource_id=scan_id, request=request)
    return {"deleted": True, "scan_id": scan_id}
