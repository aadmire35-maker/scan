"""Module 7: Uncertainty, Calibration, Limitations & Medical Safety Escalation."""

from __future__ import annotations

from typing import Any, Dict, List

URGENT_KEYWORDS = [
    "pneumothorax",
    "bleeding",
    "hemorrhage",
    "haemorrhage",
    "intracranial bleed",
    "midline shift",
    "tension",
    "acute stroke",
    "pulmonary embolism",
    "free air",
]


def evaluate_findings_and_safety(
    modality: str,
    model_result: Dict[str, Any],
    quality_result: Dict[str, Any],
    modality_warnings: List[str],
    slice_count: int = 1,
) -> Dict[str, Any]:
    """Produce honest uncertainty metrics, safety escalation level, and limitations."""
    model_status = model_result.get("model_status", "not_configured")
    findings = model_result.get("findings", []) or []

    limitations: List[str] = list(modality_warnings)
    limitations.extend(quality_result.get("issues", []) or [])
    limitations.extend(model_result.get("series_warnings", []) or [])

    limitations.append(
        "This output is for clinical decision-support and patient education only — it is NOT a medical diagnosis."
    )
    limitations.append(
        "Never start, change, or stop any prescribed medication based solely on an automated imaging report."
    )

    if model_status == "not_configured":
        limitations.append(
            "No clinically validated diagnostic AI weights are loaded for this modality. Automated abnormality detection was NOT performed."
        )
    elif model_status == "completed_validated":
        limitations.append(
            "AI outputs are preliminary and uncalibrated unless paired with an approved clinical validation report. "
            "False negatives and false positives can occur."
        )
    elif model_status == "unsupported_image":
        limitations.append(
            "This file could not be confirmed as a supported X-ray or CT medical scan."
        )

    if modality == "CT" and slice_count < 10:
        limitations.append(
            "Incomplete CT series: evaluating only a small subset of slices risks missing abnormalities elsewhere in the volume."
        )

    # Safety escalation logic (NEVER reassures blindly!)
    urgency = "routine"
    escalation_banner = None
    for f in findings:
        label = str(f.get("label", "")).lower()
        if any(k in label for k in URGENT_KEYWORDS):
            urgency = "urgent"
            escalation_banner = (
                "POTENTIALLY URGENT FINDING FLAGGED: A preliminary signal matches a potentially time-sensitive condition. "
                "Please seek immediate emergency medical evaluation or contact emergency services (e.g., 108 / 112 in India) "
                "rather than waiting for a routine appointment."
            )
            break

    if model_status in {"not_configured", "insufficient_quality", "unsupported_image"}:
        urgency = "unknown"

    uncertainty = {
        "model_status": model_status,
        "calibration_status": (
            "unverified" if model_status == "completed_validated" else "not_applicable"
        ),
        "false_negative_risk": "AI cannot rule out disease even when no abnormalities are flagged.",
        "confidence_displayed": any(f.get("confidence") is not None for f in findings),
        "requires_clinician_review": True,
        "urgency_level": urgency,
        "escalation_banner": escalation_banner,
    }

    return {
        "urgency_level": urgency,
        "escalation_banner": escalation_banner,
        "uncertainty": uncertainty,
        "limitations": limitations,
        "findings": findings,
    }
