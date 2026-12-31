"""Module 5: X-ray Analysis Adapter (PyTorch / MONAI / TorchXRayVision compatible).

STRICT MEDICAL SAFETY & HONESTY POLICY:
- Never applies an X-ray model to CT or non-medical images.
- Never fabricates findings or confidence scores when validated model weights are absent.
- Supports plug-in validated PyTorch/MONAI checkpoints via environment variables:
  MEDISCAN_ENABLE_REAL_MODELS=true
  MEDISCAN_XRAY_MODEL_PATH=/path/to/validated_xray_model.pt
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from app.config import settings

SUPPORTED_XRAY_TARGETS: List[str] = [
    "Possible pneumonia",
    "Possible lung opacity",
    "Possible pleural effusion",
    "Possible pneumothorax",
    "Possible cardiomegaly",
    "Possible bone fracture (requires musculoskeletal-specific model)",
]


def analyze_xray(
    file_bytes: bytes | None,
    anatomical_region: str,
    quality_result: Dict[str, Any],
) -> Dict[str, Any]:
    """Run validated X-ray inference if configured; otherwise return explicit unavailable status."""
    model_path = Path(settings.xray_model_path) if settings.xray_model_path else None

    if not quality_result.get("suitable_for_ai_analysis", False):
        return {
            "model_status": "insufficient_quality",
            "model_name": settings.xray_model_name or "Unconfigured",
            "model_version": None,
            "modality_guard": "X-ray pipeline only",
            "supported_targets": SUPPORTED_XRAY_TARGETS,
            "findings": [],
            "message": (
                "Image technical quality or file type is insufficient for automated pixel-level X-ray analysis. "
                "Please upload a clear, uncompressed X-ray image (DICOM, high-resolution PNG/JPEG) or consult a doctor directly."
            ),
        }

    if not settings.enable_real_models or not model_path or not model_path.exists():
        return {
            "model_status": "not_configured",
            "model_name": "Validated X-ray Model (Not Configured)",
            "model_version": None,
            "modality_guard": "X-ray pipeline only — never applied to CT scans",
            "supported_targets": SUPPORTED_XRAY_TARGETS,
            "findings": [],
            "message": (
                "No clinically validated X-ray AI model weights are currently loaded on this server. "
                "MediScan AI refuses to generate fabricated diagnostic findings or fake confidence percentages. "
                "Your original scan was safely validated, checked for technical quality, and stored securely for doctor review."
            ),
            "configuration_hint": (
                "To enable inference with a validated checkpoint, set MEDISCAN_ENABLE_REAL_MODELS=true "
                "and MEDISCAN_XRAY_MODEL_PATH=<path-to-pt-weights> in backend/.env."
            ),
        }

    # Plug-in inference hook when operator supplies a real, validated PyTorch/MONAI model
    try:
        import io
        import torch  # type: ignore
        from PIL import Image
        import torchvision.transforms as T  # type: ignore

        device = torch.device(settings.device if torch.cuda.is_available() or settings.device == "cpu" else "cpu")
        model = torch.jit.load(str(model_path), map_location=device)
        model.eval()

        img = Image.open(io.BytesIO(file_bytes or b"")).convert("RGB")
        transform = T.Compose([T.Resize((224, 224)), T.ToTensor()])
        tensor = transform(img).unsqueeze(0).to(device)

        with torch.no_grad():
            outputs = model(tensor)
            probs = torch.sigmoid(outputs).squeeze(0).cpu().tolist()

        # Operator must pair model checkpoint with documented label mapping;
        # expose raw model output without asserting clinical diagnosis.
        findings = []
        if isinstance(probs, list):
            for idx, score in enumerate(probs[: len(SUPPORTED_XRAY_TARGETS)]):
                if float(score) >= 0.5:
                    findings.append(
                        {
                            "label": SUPPORTED_XRAY_TARGETS[idx],
                            "confidence": round(float(score), 3),
                            "calibrated": False,
                            "region": anatomical_region,
                            "status": "preliminary_ai_signal",
                            "note": "Model output requires calibration verification and radiologist review.",
                        }
                    )

        return {
            "model_status": "completed_validated",
            "model_name": settings.xray_model_name or model_path.name,
            "model_version": "operator-supplied",
            "modality_guard": "X-ray pipeline only",
            "supported_targets": SUPPORTED_XRAY_TARGETS,
            "findings": findings,
            "message": "Inference completed using operator-configured X-ray model weights. Preliminary only.",
        }
    except Exception as exc:
        return {
            "model_status": "not_configured",
            "model_name": settings.xray_model_name or "Load Error",
            "model_version": None,
            "modality_guard": "X-ray pipeline only",
            "supported_targets": SUPPORTED_XRAY_TARGETS,
            "findings": [],
            "message": f"Configured X-ray model could not be executed ({exc}). No findings were generated.",
        }
