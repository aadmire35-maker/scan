"""Module 9: Smart Doctor Specialty Recommendation Engine (never diagnoses)."""

from __future__ import annotations

from typing import Dict, List


def recommend_specialties(
    modality: str,
    anatomical_region: str,
    patient_note: str = "",
) -> List[Dict[str, str]]:
    """Suggest relevant medical specialties based on scan region and context — NOT a diagnosis."""
    text = f"{modality} {anatomical_region} {patient_note}".lower()
    recs: List[Dict[str, str]] = [
        {
            "specialty": "Radiologist",
            "reason": "Qualified radiologists independently interpret original X-ray and CT scan images.",
            "priority": "primary",
        }
    ]

    if any(k in text for k in ["chest", "lung", "thorax", "pulmon", "pneumon", "cough", "breath", "pleural", "hrct", "cxr"]):
        recs.insert(
            0,
            {
                "specialty": "Pulmonologist",
                "reason": "Relevant for chest and lung imaging concerns or respiratory symptoms.",
                "priority": "primary",
            },
        )
    if any(k in text for k in ["cardio", "heart", "cardiomegaly"]):
        recs.append(
            {
                "specialty": "Cardiologist",
                "reason": "May be helpful if heart size or cardiac symptoms require evaluation.",
                "priority": "secondary",
            }
        )
    if any(k in text for k in ["bone", "fracture", "ortho", "knee", "wrist", "hand", "ankle", "spine", "shoulder", "hip", "limb"]):
        recs.insert(
            0,
            {
                "specialty": "Orthopaedic Specialist",
                "reason": "Relevant for bone, joint, spine, or musculoskeletal imaging concerns.",
                "priority": "primary",
            },
        )
    if any(k in text for k in ["brain", "head", "cranial", "neuro", "bleed", "stroke", "ncct"]):
        recs.insert(
            0,
            {
                "specialty": "Neurologist",
                "reason": "Relevant for brain or cranial imaging concerns and neurological evaluation.",
                "priority": "primary",
            },
        )
        recs.append(
            {
                "specialty": "Neurosurgeon",
                "reason": "Relevant if a neurologist or radiologist advises neurosurgical review.",
                "priority": "secondary",
            },
        )

    recs.append(
        {
            "specialty": "General Physician",
            "reason": "Good first point of contact for general evaluation and specialist referrals.",
            "priority": "secondary",
        }
    )

    # Deduplicate preserving order
    seen = set()
    unique: List[Dict[str, str]] = []
    for r in recs:
        if r["specialty"] not in seen:
            seen.add(r["specialty"])
            unique.append(r)
    return unique
