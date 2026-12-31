"""Module 2: Modality Classification (DICOM tags + image characteristics + explicit limitations)."""

from __future__ import annotations

import io
from typing import Any, Dict, Optional

import numpy as np
from PIL import Image


def classify_modality(
    ext: str,
    file_bytes: Optional[bytes],
    dicom_metadata: Dict[str, Any],
    pdf_info: Optional[Dict[str, Any]] = None,
    slice_count: int = 1,
    filename: str = "",
) -> Dict[str, Any]:
    """
    Classify uploaded input into:
      - 'X-ray'
      - 'CT'
      - 'Other Medical'
      - 'Non-medical/Unsupported'

    Honesty rule: When no trained modality CNN model is configured, rely strictly on
    DICOM headers, PDF metadata/keywords, and transparent image statistics rather than
    fabricating diagnostic certainty.
    """
    # 1. Authoritative DICOM Modality tag
    dcm_mod = str(dicom_metadata.get("Modality", "")).upper().strip()
    if dcm_mod in {"CR", "DX", "RG", "RF", "PX"}:
        return {
            "modality": "X-ray",
            "confidence": 0.99,
            "source": f"DICOM tag (0008,0060)={dcm_mod}",
            "is_series": slice_count > 1,
            "warnings": [],
        }
    if dcm_mod == "CT":
        warnings = []
        if slice_count == 1:
            warnings.append(
                "Only 1 CT slice was uploaded. A diagnostic CT examination requires a full multi-slice series."
            )
        return {
            "modality": "CT",
            "confidence": 0.99,
            "source": "DICOM tag (0008,0060)=CT",
            "is_series": slice_count > 1,
            "warnings": warnings,
        }
    if dcm_mod in {"MR", "MRI", "US", "NM", "PT", "MG", "XA"}:
        return {
            "modality": "Other Medical",
            "confidence": 0.95,
            "source": f"DICOM tag (0008,0060)={dcm_mod}",
            "is_series": slice_count > 1,
            "warnings": [
                f"Detected DICOM modality '{dcm_mod}', which is outside MediScan AI's current X-ray/CT analysis adapters."
            ],
        }

    # 2. PDF Report Inspection
    if ext == ".pdf":
        text = ((pdf_info or {}).get("text_preview") or "").lower()
        img_count = int((pdf_info or {}).get("embedded_image_count") or 0)
        if any(k in text for k in ["ct scan", "computed tomography", "hrct", "ncct", "axial slice"]):
            return {
                "modality": "CT",
                "confidence": None,
                "source": "PDF text keyword heuristic (unvalidated)",
                "is_series": False,
                "warnings": [
                    "PDF report contains CT-related terminology. Upload original DICOM series for full volumetric review."
                ],
            }
        if any(k in text for k in ["x-ray", "xray", "radiograph", "cxr", "chest pa"]):
            return {
                "modality": "X-ray",
                "confidence": None,
                "source": "PDF text keyword heuristic (unvalidated)",
                "is_series": False,
                "warnings": [
                    "PDF report contains X-ray-related terminology. Original DICOM/high-res image recommended for clinical review."
                ],
            }
        return {
            "modality": "Other Medical" if img_count > 0 else "Non-medical/Unsupported",
            "confidence": None,
            "source": "PDF structural inspection",
            "is_series": False,
            "warnings": [
                "Could not confirm X-ray or CT modality from this PDF. Please verify file contents or upload original imaging."
            ],
        }

    # 3. Multiple raster images uploaded together strongly suggest a CT slice stack (still unvalidated)
    lower_name = filename.lower()
    if slice_count >= 3:
        return {
            "modality": "CT",
            "confidence": None,
            "source": "Multi-slice upload heuristic (unvalidated — no DICOM header)",
            "is_series": True,
            "warnings": [
                f"Grouped {slice_count} images as a putative CT slice stack. Confirm modality manually before clinical interpretation."
            ],
        }

    # 4. Single JPEG / PNG statistical screening (detect clearly colorful non-medical photos)
    if file_bytes and ext in {".jpg", ".jpeg", ".png"}:
        try:
            img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            arr = np.asarray(img.resize((256, 256)), dtype=np.float32)
            # Measure inter-channel saturation: true radiographs/CTs are nearly grayscale
            rg_diff = np.mean(np.abs(arr[:, :, 0] - arr[:, :, 1]))
            rb_diff = np.mean(np.abs(arr[:, :, 0] - arr[:, :, 2]))
            gb_diff = np.mean(np.abs(arr[:, :, 1] - arr[:, :, 2]))
            color_spread = float((rg_diff + rb_diff + gb_diff) / 3.0)

            gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
            dark_border_ratio = float(
                np.mean(
                    np.concatenate(
                        [gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]]
                    )
                    < 45
                )
            )
            std_dev = float(np.std(gray))

            if color_spread > 18.0:
                return {
                    "modality": "Non-medical/Unsupported",
                    "confidence": None,
                    "source": "Image grayscale/color-spread screening (heuristic)",
                    "is_series": False,
                    "warnings": [
                        f"High color saturation detected (channel spread={color_spread:.1f}). Standard X-ray and CT images are grayscale. "
                        "This file may be a non-medical photograph or heavily annotated screenshot."
                    ],
                }

            if std_dev < 10.0:
                return {
                    "modality": "Non-medical/Unsupported",
                    "confidence": None,
                    "source": "Image dynamic-range screening (heuristic)",
                    "is_series": False,
                    "warnings": [
                        "Image has extremely low contrast / appears nearly blank or uniform."
                    ],
                }

            # Check filename cue only transparently (never as calibrated AI confidence)
            if any(k in lower_name for k in ["ct", "axial", "hrct", "ncct", "slice"]):
                return {
                    "modality": "CT",
                    "confidence": None,
                    "source": "Grayscale image + filename hint (unvalidated heuristic)",
                    "is_series": False,
                    "warnings": [
                        "Single raster image classified provisionally as CT from filename hint. A single slice is NOT a complete CT exam."
                    ],
                }

            if any(k in lower_name for k in ["xray", "x-ray", "cxr", "chest", "rad", "bone", "fracture"]):
                return {
                    "modality": "X-ray",
                    "confidence": None,
                    "source": "Grayscale image + filename hint (unvalidated heuristic)",
                    "is_series": False,
                    "warnings": [
                        "Classified provisionally without DICOM metadata or validated modality neural network. Verify modality manually."
                    ],
                }

            # Default grayscale medical-like image
            if dark_border_ratio > 0.35 and abs(img.width - img.height) / max(img.width, img.height) < 0.12:
                return {
                    "modality": "CT",
                    "confidence": None,
                    "source": "Grayscale square dark-border heuristic (unvalidated)",
                    "is_series": False,
                    "warnings": [
                        "Provisional modality estimate only (no DICOM header, no validated modality classifier configured). "
                        "Single slice is insufficient for complete CT evaluation."
                    ],
                }

            return {
                "modality": "X-ray",
                "confidence": None,
                "source": "Grayscale radiographic heuristic (unvalidated)",
                "is_series": False,
                "warnings": [
                    "Provisional modality estimate only: no DICOM metadata present and no validated modality classifier weights are loaded."
                ],
            }
        except Exception as exc:
            return {
                "modality": "Non-medical/Unsupported",
                "confidence": None,
                "source": "Image decode failure",
                "is_series": False,
                "warnings": [f"Could not decode image data: {exc}"],
            }

    return {
        "modality": "Other Medical" if ext in {".dcm", ".dicom"} else "Non-medical/Unsupported",
        "confidence": None,
        "source": "Extension fallback (no pixel data parsed)",
        "is_series": slice_count > 1,
        "warnings": [
            "Could not extract enough metadata or pixel statistics to verify imaging modality."
        ],
    }
