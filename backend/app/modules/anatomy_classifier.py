"""Module 4: Anatomical Region Classification (DICOM metadata + patient hint)."""

from __future__ import annotations

from typing import Any, Dict, Optional

REGION_KEYWORDS = {
    "Chest / Thorax": ["chest", "thorax", "lung", "cxr", "pulmon", "cardiac", "heart", "rib", "hrct"],
    "Brain / Head": ["brain", "head", "skull", "cranial", "ncct", "neuro", "sinus"],
    "Musculoskeletal / Bone": ["bone", "fracture", "knee", "hand", "wrist", "ankle", "elbow", "shoulder", "hip", "femur", "tibia", "foot", "limb", "ortho"],
    "Spine": ["spine", "cervical", "lumbar", "thoracic", "vertebra"],
    "Abdomen / Pelvis": ["abdomen", "pelvis", "liver", "kidney", "renal", "kub", "bowel"],
}


def classify_anatomical_region(
    dicom_metadata: Dict[str, Any],
    filename: str = "",
    body_region_hint: Optional[str] = None,
    pdf_text: str = "",
) -> Dict[str, Any]:
    """Identify anatomical region strictly from DICOM BodyPartExamined, user hint, or text."""
    body_part = str(dicom_metadata.get("BodyPartExamined", "")).strip()
    if body_part:
        upper = body_part.upper()
        for region, keywords in REGION_KEYWORDS.items():
            if any(k.upper() in upper for k in keywords):
                return {
                    "region": region,
                    "raw_dicom_body_part": body_part,
                    "source": "DICOM tag (0018,0015) BodyPartExamined",
                }
        return {
            "region": body_part.title(),
            "raw_dicom_body_part": body_part,
            "source": "DICOM tag (0018,0015) BodyPartExamined",
        }

    if body_region_hint and body_region_hint.strip() and body_region_hint.strip().lower() != "auto":
        return {
            "region": body_region_hint.strip(),
            "source": "User-provided anatomical region hint",
        }

    combined = f"{filename} {dicom_metadata.get('SeriesDescription', '')} {dicom_metadata.get('StudyDescription', '')} {pdf_text}".lower()
    for region, keywords in REGION_KEYWORDS.items():
        if any(k in combined for k in keywords):
            return {
                "region": region,
                "source": "Filename / series description keyword hint (unvalidated)",
            }

    return {
        "region": "Unspecified (manual confirmation required)",
        "source": "No validated anatomy classifier configured",
    }
