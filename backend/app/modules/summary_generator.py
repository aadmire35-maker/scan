"""Module 8: Medical Summary Generator (Simple Patient Summary + Professional Medical Summary)."""

from __future__ import annotations

from typing import Any, Dict, List


def generate_summaries(
    patient_name: str,
    modality: str,
    anatomical_region: str,
    quality_result: Dict[str, Any],
    model_result: Dict[str, Any],
    safety_result: Dict[str, Any],
    dicom_metadata: Dict[str, Any],
    slice_count: int = 1,
    is_synthetic_example: bool = False,
) -> Dict[str, Any]:
    """Generate both patient-friendly and structured professional preliminary summaries."""
    model_status = model_result.get("model_status", "not_configured")
    findings = safety_result.get("findings", []) or []
    limitations = safety_result.get("limitations", []) or []
    q_status = quality_result.get("status", "unavailable")
    metrics = quality_result.get("metrics", {}) or {}

    synthetic_prefix = (
        "[SYNTHETIC EDUCATIONAL EXAMPLE — NOT A REAL PATIENT SCAN OR DIAGNOSIS]\n\n"
        if is_synthetic_example
        else ""
    )

    # --- A. Simple Patient Summary ---
    if model_status == "not_configured":
        simple_summary = (
            f"{synthetic_prefix}"
            f"Your uploaded file has been securely received and classified provisionally as: {modality} "
            f"(region: {anatomical_region}). Technical image quality check status: {q_status.replace('_', ' ')}.\n\n"
            "Automated AI abnormality detection is currently UNAVAILABLE because no clinically validated AI model "
            "weights are configured on this server for this scan type. No medical findings were invented or guessed.\n\n"
            "Recommended next step: Share this securely stored scan with a qualified radiologist or specialist "
            "using Find Doctors or Appointment Booking so they can review the original image properly."
        )
        next_steps = [
            "Review the technical image quality notes below to verify your file is clear.",
            "If this is a CT scan, ensure you upload the complete multi-slice DICOM series if available.",
            "Select a verified radiologist or relevant specialist to review your original scan.",
            "If you are experiencing severe symptoms (chest pain, shortness of breath, sudden weakness, severe injury), seek emergency care immediately.",
        ]
    elif model_status == "unsupported_image":
        simple_summary = (
            f"{synthetic_prefix}"
            "The uploaded file could not be confirmed as a supported medical X-ray or CT scan. "
            "No diagnostic analysis was performed.\n\n"
            "Please upload an original JPG, PNG, DICOM (.dcm), or PDF containing a valid X-ray or CT scan, "
            "or consult a healthcare professional directly."
        )
        next_steps = [
            "Check that you selected the right medical image file (grayscale X-ray or CT scan).",
            "Upload the original DICOM (.dcm) file exported by the diagnostic centre when possible.",
            "Book a doctor consultation if you need help interpreting a printed report.",
        ]
    elif model_status == "insufficient_quality":
        simple_summary = (
            f"{synthetic_prefix}"
            f"Your file ({modality}) was stored safely, but its technical quality or format is insufficient "
            "for automated image analysis (for example, low resolution, low contrast, blur, or PDF format).\n\n"
            "No abnormalities were assessed. Please share the clearest original copy with your doctor."
        )
        next_steps = [
            "Re-upload a sharper, well-lit, higher-resolution image or the original DICOM file.",
            "Consult a qualified doctor or radiologist with the original hospital film/CD.",
        ]
    elif findings:
        labels = ", ".join(str(f.get("label", "unusual appearance")) for f in findings)
        simple_summary = (
            f"{synthetic_prefix}"
            f"An area requiring clinical attention ({labels}) has been flagged by the preliminary AI model "
            f"in the uploaded {modality} ({anatomical_region}). "
            "This result is preliminary and is NOT a confirmed diagnosis.\n\n"
            "Please consult a qualified radiologist or physician to review the original image alongside your symptoms."
        )
        next_steps = [
            "Book a consultation with a verified radiologist or appropriate specialist.",
            "Bring or share the original full-resolution scan along with this preliminary summary.",
            "If you have urgent or worsening symptoms, seek immediate emergency medical attention.",
        ]
    else:
        simple_summary = (
            f"{synthetic_prefix}"
            f"The configured preliminary model did not flag any high-signal abnormalities among its supported targets "
            f"in this {modality} ({anatomical_region}).\n\n"
            "IMPORTANT: An unremarkable AI screen does NOT rule out medical conditions and is NOT a medical diagnosis. "
            "Always have your scan reviewed by a qualified doctor, especially if you have symptoms."
        )
        next_steps = [
            "Have a qualified doctor or radiologist independently confirm the original scan.",
            "Do not ignore persistent or worsening symptoms based on a preliminary screen.",
        ]

    # --- B. Professional Medical Summary ---
    finding_lines: List[str] = []
    if findings:
        for idx, f in enumerate(findings, 1):
            conf = f.get("confidence")
            conf_str = f" (raw score: {conf}, calibrated={f.get('calibrated', False)})" if conf is not None else ""
            finding_lines.append(f"  {idx}. {f.get('label')} — {f.get('region', anatomical_region)}{conf_str}")
    else:
        finding_lines.append(
            "  - None generated (either model not configured, insufficient quality, unsupported modality, or no thresholded signals)."
        )

    res_str = (
        f"{metrics.get('width')}x{metrics.get('height')} px"
        if metrics.get("width") and metrics.get("height")
        else "N/A"
    )
    dcm_summary = dicom_metadata.get("Modality", "Absent")
    series_desc = dicom_metadata.get("SeriesDescription", "N/A")

    professional_summary = (
        f"{synthetic_prefix}"
        "MEDISCAN AI — STRUCTURED PRELIMINARY IMAGING REPORT (DECISION-SUPPORT ONLY)\n"
        f"Patient Reference: {patient_name}\n"
        f"Detected Modality: {modality} | DICOM Modality Tag: {dcm_summary} | Slices: {slice_count}\n"
        f"Anatomical Region: {anatomical_region}\n"
        f"Series Description: {series_desc}\n"
        f"Technical Quality: {q_status} | Dimensions: {res_str}\n"
        f"AI Model Status: {model_status} | Model: {model_result.get('model_name', 'Unconfigured')}\n"
        f"Urgency Flag: {safety_result.get('urgency_level', 'unknown').upper()}\n\n"
        "Preliminary Observations / Model Signals:\n"
        + "\n".join(finding_lines)
        + "\n\nKey Limitations & Safety Notes:\n"
        + "\n".join(f"  * {lim}" for lim in limitations[:8])
        + "\n\nClinical Review Status: PENDING INDEPENDENT PHYSICIAN / RADIOLOGIST ASSESSMENT.\n"
        "Original imaging must always be reviewed directly before any clinical decision."
    )

    return {
        "simple_summary": simple_summary,
        "professional_summary": professional_summary,
        "recommended_next_steps": next_steps,
    }
