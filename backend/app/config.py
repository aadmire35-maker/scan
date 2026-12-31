"""Application configuration loaded from environment variables."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


def _load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_BACKEND_DIR = Path(__file__).resolve().parent.parent
_load_dotenv(_BACKEND_DIR / ".env")


def _as_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _normalize_origin(value: str) -> str:
    val = value.strip().rstrip("/")
    if not val:
        return ""
    if not val.startswith(("http://", "https://")):
        return f"https://{val}"
    return val


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("MEDISCAN_APP_NAME", "MediScan AI")
    env: str = os.getenv("MEDISCAN_ENV", "development")
    database_url: str = os.getenv(
        "MEDISCAN_DATABASE_URL", f"sqlite:///{(_BACKEND_DIR / 'mediscan.db').as_posix()}"
    )
    cors_origins: List[str] = field(
        default_factory=lambda: [
            _normalize_origin(o)
            for o in os.getenv(
                "MEDISCAN_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
            ).split(",")
            if o.strip()
        ]
    )
    cors_origin_regex: str = os.getenv("MEDISCAN_CORS_ORIGIN_REGEX", "")
    public_base_url: str = _normalize_origin(
        os.getenv("MEDISCAN_PUBLIC_BASE_URL") or "http://localhost:5173"
    )
    api_base_url: str = _normalize_origin(
        os.getenv("MEDISCAN_API_BASE_URL") or "http://localhost:8000"
    )

    jwt_secret: str = os.getenv("MEDISCAN_JWT_SECRET", "mediscan-dev-ephemeral-secret-change-me")
    jwt_expiry_minutes: int = int(os.getenv("MEDISCAN_JWT_EXPIRY_MINUTES", "120"))
    encryption_key_raw: str = os.getenv("MEDISCAN_ENCRYPTION_KEY", "")
    upload_dir: Path = Path(os.getenv("MEDISCAN_UPLOAD_DIR", str(_BACKEND_DIR / "secure_storage")))
    max_upload_mb: int = int(os.getenv("MEDISCAN_MAX_UPLOAD_MB", "25"))
    rate_limit_per_minute: int = int(os.getenv("MEDISCAN_RATE_LIMIT_PER_MINUTE", "180"))

    # AI Model Configuration (never fabricated when disabled/missing)
    enable_real_models: bool = _as_bool("MEDISCAN_ENABLE_REAL_MODELS", False)
    xray_model_path: str = os.getenv("MEDISCAN_XRAY_MODEL_PATH", "")
    xray_model_name: str = os.getenv("MEDISCAN_XRAY_MODEL_NAME", "Unconfigured")
    ct_model_path: str = os.getenv("MEDISCAN_CT_MODEL_PATH", "")
    ct_model_name: str = os.getenv("MEDISCAN_CT_MODEL_NAME", "Unconfigured")
    modality_model_path: str = os.getenv("MEDISCAN_MODALITY_MODEL_PATH", "")
    device: str = os.getenv("MEDISCAN_DEVICE", "cpu")

    # WhatsApp Business Cloud API
    whatsapp_enabled: bool = _as_bool("MEDISCAN_WHATSAPP_ENABLED", False)
    whatsapp_phone_number_id: str = os.getenv("MEDISCAN_WHATSAPP_PHONE_NUMBER_ID", "")
    whatsapp_access_token: str = os.getenv("MEDISCAN_WHATSAPP_ACCESS_TOKEN", "")
    whatsapp_api_version: str = os.getenv("MEDISCAN_WHATSAPP_API_VERSION", "v21.0")
    whatsapp_template_name: str = os.getenv(
        "MEDISCAN_WHATSAPP_TEMPLATE_NAME", "mediscan_consultation_request"
    )
    whatsapp_template_lang: str = os.getenv("MEDISCAN_WHATSAPP_TEMPLATE_LANG", "en")

    # SMTP Email
    smtp_enabled: bool = _as_bool("MEDISCAN_SMTP_ENABLED", False)
    smtp_host: str = os.getenv("MEDISCAN_SMTP_HOST", "")
    smtp_port: int = int(os.getenv("MEDISCAN_SMTP_PORT", "587"))
    smtp_user: str = os.getenv("MEDISCAN_SMTP_USER", "")
    smtp_password: str = os.getenv("MEDISCAN_SMTP_PASSWORD", "")
    smtp_from: str = os.getenv("MEDISCAN_SMTP_FROM", "no-reply@mediscan.example")

    @property
    def encryption_key_bytes(self) -> bytes:
        """Return a stable 32-byte key for AES-256-GCM medical file encryption."""
        if self.encryption_key_raw:
            return hashlib.sha256(self.encryption_key_raw.encode("utf-8")).digest()
        return hashlib.sha256(f"{self.jwt_secret}:aes256gcm-storage".encode("utf-8")).digest()

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def whatsapp_configured(self) -> bool:
        return bool(
            self.whatsapp_enabled
            and self.whatsapp_phone_number_id
            and self.whatsapp_access_token
        )


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
