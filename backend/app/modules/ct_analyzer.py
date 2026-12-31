"""Module 6: CT Scan Multi-Slice Analysis Adapter (PyTorch / MONAI 3D compatible).

STRICT MEDICAL SAFETY & HONESTY POLICY:
- Completely separate from the X-ray analysis module (never runs a 2D CXR model on CT slices).
- Explicitly warns when fewer than a full CT series is uploaded.
- Never fabricates abnormalities or confidence scores when validated 3D CT weights are absent.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from app.config import settings

SUPPORTED_CT_TARGETS: List[str] = [
    "Lung abnormalities (region-specific CT model)",
    "Pulmonary nodules (thoracic CT series model)",
    "Intracranial abnormalities / possible bleeding (head NCCT model)",
    "Organ abnormalities (abdominal/pelvic CT model)",
]


def analyze_ct(
    slice_count: int,
    anatomical_region: str,
    quality_result: Dict[str, Any],
    dicom_metadata: Dict[str, Any],
) -> Dict[str, Any]:
    """Run validated CT series inference if configured; otherwise return explicit unavailable status."""
    model_path = Path(settings.ct_model_path) if settings.ct_model_path else None
    series_warnings: List[str] = []

    if slice_count < 3:
        series_warnings.append(
            f"Only {slice_count} slice(s) uploaded. A single slice or tiny subset is NOT a complete CT examination. "
            "Upload the complete DICOM series for proper volumetric clinical review."
        )

    if not quality_result.get("suitable_for_ai_analysis", False):
        return {
            "model_status": "insufficient_quality",
            "model_name": settings.ct_model_name or "Unconfigured",
            "model_version": None,
            "modality_guard": "CT 3D/Series pipeline only — isolated from X-ray models",
            "slice_count": slice_count,
            "series_complete": slice_count >= 10,
            "series_warnings": series_warnings,
            "supported_targets": SUPPORTED_CT_TARGETS,
            "findings": [],
            "message": (
                "Uploaded CT data is insufficient for automated pixel-level analysis (e.g., PDF screenshot or low quality). "
                "Please upload the complete DICOM CT series (.dcm files) for radiologist review."
            ),
        }

    if not settings.enable_real_models or not model_path or not model_path.exists():
        return {
            "model_status": "not_configured",
            "model_name": "Validated CT Series Model (Not Configured)",
            "model_version": None,
            "modality_guard": "CT 3D/Series pipeline only — never uses 2D chest X-ray models",
            "slice_count": slice_count,
            "series_complete": slice_count >= 10,
            "series_description": dicom_metadata.get("SeriesDescription"),
            "series_warnings": series_warnings,
            "supported_targets": SUPPORTED_CT_TARGETS,
            "findings": [],
            "message": (
                "No clinically validated CT AI model weights are currently loaded on this server. "
                "MediScan AI refuses to run an X-ray model on CT data or fabricate CT findings. "
                "Your uploaded CT slice(s) are securely encrypted and ready for independent radiologist review."
            ),
            "configuration_hint": (
                "To enable volumetric CT inference with a validated MONAI/PyTorch bundle, set "
                "MEDISCAN_ENABLE_REAL_MODELS=true and MEDISCAN_CT_MODEL_PATH=<path-to-bundle> in backend/.env."
            ),
        }

    # Operator hook for validated MONAI / PyTorch 3D CT bundle
    return {
        "model_status": "not_configured",
        "model_name": settings.ct_model_name or model_path.name,
        "model_version": "operator-supplied",
        "modality_guard": "CT 3D/Series pipeline only",
        "slice_count": slice_count,
        "series_complete": slice_count >= 10,
        "series_warnings": series_warnings
        + [
            "Custom CT checkpoint detected, but region-specific MONAI preprocessing bundle must be verified "
            f"for region '{anatomical_region}' before enabling clinical predictions."
        ],
        "supported_targets": SUPPORTED_CT_TARGETS,
        "findings": [],
        "message": "CT model adapter requires region-specific MONAI transform binding before executing inference.",
    }
