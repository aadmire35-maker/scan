"""Module 3: Technical Image Quality Assessment using OpenCV & NumPy (non-diagnostic)."""

from __future__ import annotations

import io
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
from PIL import Image


def assess_image_quality(
    file_bytes: Optional[bytes],
    ext: str,
    dicom_metadata: Dict[str, Any],
    slice_count: int = 1,
) -> Dict[str, Any]:
    """
    Compute genuine technical image quality metrics:
      - Resolution (width x height)
      - Mean luminance & standard deviation (contrast)
      - Clipping ratio (over/under-exposed pixels)
      - Sharpness (Laplacian variance)
      - Aspect ratio & bit depth notes

    Clearly marked as TECHNICAL quality only — never a diagnostic assessment.
    """
    issues: List[str] = []

    if ext == ".pdf":
        return {
            "status": "limited",
            "suitable_for_ai_analysis": False,
            "assessment_type": "PDF Document Check",
            "metrics": {"slice_count": slice_count},
            "issues": [
                "PDF documents often contain compressed screenshots rather than raw diagnostic pixels. "
                "Upload original DICOM (.dcm) or high-resolution PNG/JPEG images whenever available."
            ],
            "note": "Technical check only; PDFs cannot be processed directly by pixel-level X-ray/CT AI models.",
        }

    if ext in {".dcm", ".dicom"} and dicom_metadata:
        rows = dicom_metadata.get("Rows")
        cols = dicom_metadata.get("Columns")
        bits = dicom_metadata.get("BitsAllocated")
        metrics: Dict[str, Any] = {
            "width": int(cols) if str(cols).isdigit() else None,
            "height": int(rows) if str(rows).isdigit() else None,
            "bits_allocated": int(bits) if str(bits).isdigit() else None,
            "slice_count": slice_count,
        }
        # Attempt real pixel analysis if pydicom is available
        try:
            import pydicom  # type: ignore

            if file_bytes:
                ds = pydicom.dcmread(io.BytesIO(file_bytes), force=True)
                arr = ds.pixel_array.astype("float32")
                if arr.ndim == 3:
                    arr = arr[arr.shape[0] // 2]
                norm = arr - arr.min()
                denom = norm.max() if norm.max() > 0 else 1.0
                gray = (norm / denom * 255.0).clip(0, 255).astype(np.uint8)
                lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                metrics.update(
                    {
                        "width": int(gray.shape[1]),
                        "height": int(gray.shape[0]),
                        "mean_intensity": round(float(np.mean(gray)), 1),
                        "contrast_std": round(float(np.std(gray)), 1),
                        "sharpness_laplacian_var": round(lap_var, 1),
                    }
                )
        except Exception:
            issues.append(
                "DICOM pixel matrix preview requires pydicom in the runtime environment; header metadata was still validated."
            )
        return {
            "status": "good" if not issues else "acceptable_with_notes",
            "suitable_for_ai_analysis": bool(metrics.get("width") and metrics.get("height")),
            "assessment_type": "DICOM Technical Check",
            "metrics": metrics,
            "issues": issues,
            "note": "Technical metadata/quality metrics only — does not reflect diagnostic adequacy.",
        }

    if not file_bytes or ext not in {".jpg", ".jpeg", ".png"}:
        return {
            "status": "unavailable",
            "suitable_for_ai_analysis": False,
            "assessment_type": "Unavailable",
            "metrics": {},
            "issues": ["Could not inspect pixel data for technical quality assessment."],
            "note": "Technical check unavailable.",
        }

    try:
        img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        width, height = img.size
        arr_rgb = np.asarray(img)
        gray = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2GRAY)

        mean_val = float(np.mean(gray))
        std_val = float(np.std(gray))
        under_exp = float(np.mean(gray <= 5) * 100.0)
        over_exp = float(np.mean(gray >= 250) * 100.0)
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        if min(width, height) < 256:
            issues.append(
                f"Low resolution ({width}×{height} px). Images smaller than 256 px may lose fine anatomical detail."
            )
        if std_val < 20.0:
            issues.append(
                f"Low image contrast (std={std_val:.1f}). Image may appear washed out or overly flat."
            )
        if over_exp > 35.0:
            issues.append(
                f"High proportion of saturated white pixels ({over_exp:.1f}%). Possible overexposure or crop glare."
            )
        if lap_var < 25.0:
            issues.append(
                f"Possible blur / low edge sharpness (Laplacian variance={lap_var:.1f})."
            )
        if slice_count == 1 and min(width, height) >= 256:
            pass

        if len(issues) == 0:
            status = "good"
        elif any("Low resolution" in i or "Low image contrast" in i for i in issues):
            status = "poor"
        else:
            status = "acceptable_with_notes"

        return {
            "status": status,
            "suitable_for_ai_analysis": status != "poor",
            "assessment_type": "OpenCV Technical Quality Analysis",
            "metrics": {
                "width": width,
                "height": height,
                "aspect_ratio": round(width / max(height, 1), 2),
                "mean_intensity": round(mean_val, 1),
                "contrast_std": round(std_val, 1),
                "sharpness_laplacian_var": round(lap_var, 1),
                "underexposed_pct": round(under_exp, 1),
                "overexposed_pct": round(over_exp, 1),
                "slice_count": slice_count,
            },
            "issues": issues,
            "note": "Real technical pixel metrics computed with OpenCV/NumPy. Technical quality does NOT guarantee clinical adequacy.",
        }
    except Exception as exc:
        return {
            "status": "unavailable",
            "suitable_for_ai_analysis": False,
            "assessment_type": "Error",
            "metrics": {},
            "issues": [f"Image quality analysis failed: {exc}"],
            "note": "Technical check failed.",
        }
