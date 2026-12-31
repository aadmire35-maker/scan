"""Module 1: Image Upload, Validation, Safe De-identified DICOM Parsing & AES-256-GCM Storage."""

from __future__ import annotations

import hashlib
import io
import json
import re
import struct
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from Crypto.Cipher import AES
from PIL import Image

from app.config import settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".dcm", ".dicom", ".pdf"}
ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
ALLOWED_DICOM_EXTS = {".dcm", ".dicom"}

# Safe DICOM tags to expose (explicitly EXCLUDES PatientName, PatientID, DOB, Address, Institution)
SAFE_DICOM_TAGS = {
    (0x0008, 0x0060): "Modality",
    (0x0008, 0x0070): "Manufacturer",
    (0x0008, 0x1030): "StudyDescription",
    (0x0008, 0x103E): "SeriesDescription",
    (0x0018, 0x0015): "BodyPartExamined",
    (0x0018, 0x0050): "SliceThickness",
    (0x0018, 0x5101): "ViewPosition",
    (0x0020, 0x000E): "SeriesInstanceUID",
    (0x0020, 0x0013): "InstanceNumber",
    (0x0028, 0x0010): "Rows",
    (0x0028, 0x0011): "Columns",
    (0x0028, 0x0100): "BitsAllocated",
    (0x0028, 0x0004): "PhotometricInterpretation",
}

SENSITIVE_DICOM_TAGS_STRIPPED = [
    "(0010,0010) PatientName",
    "(0010,0020) PatientID",
    "(0010,0030) PatientBirthDate",
    "(0010,0040) PatientSex (masked)",
    "(0008,0080) InstitutionName",
    "(0008,0090) ReferringPhysicianName",
]


def sanitize_filename(filename: str) -> str:
    clean = Path(filename).name
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", clean)
    return clean[:180] or "upload.bin"


def detect_magic_type(data: bytes, ext: str) -> Tuple[bool, str]:
    """Validate file signature (magic bytes) to prevent spoofed uploads."""
    if not data:
        return False, "Empty file uploaded."
    if ext in {".jpg", ".jpeg"}:
        if data[:3] == b"\xff\xd8\xff":
            return True, "image/jpeg"
        return False, "File extension is JPG/JPEG but file header does not match JPEG format."
    if ext == ".png":
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return True, "image/png"
        return False, "File extension is PNG but file header does not match PNG format."
    if ext == ".pdf":
        if data[:4] == b"%PDF":
            return True, "application/pdf"
        return False, "File extension is PDF but file header does not match PDF format."
    if ext in ALLOWED_DICOM_EXTS:
        # Standard DICOM Part 10 has 128-byte preamble + 'DICM'
        if len(data) > 132 and data[128:132] == b"DICM":
            return True, "application/dicom"
        # Allow raw DICOM without preamble if group 0008 appears early in little-endian
        if len(data) > 16 and data[0:2] in (b"\x08\x00", b"\x02\x00"):
            return True, "application/dicom"
        return False, "File does not appear to be a valid DICOM (.dcm) file."
    return False, f"Unsupported file extension: {ext}"


def _parse_dicom_pure_python(data: bytes) -> Dict[str, Any]:
    """Lightweight pure-Python DICOM Part 10 explicit-VR LE metadata extractor (privacy-safe)."""
    metadata: Dict[str, Any] = {
        "parser": "builtin_dicom_part10",
        "privacy_stripped_tags": SENSITIVE_DICOM_TAGS_STRIPPED,
    }
    if len(data) < 132 or data[128:132] != b"DICM":
        metadata["note"] = "No standard Part 10 DICM preamble found; limited tag extraction."
        return metadata

    pos = 132
    long_vrs = {b"OB", b"OD", b"OF", b"OL", b"OW", b"SQ", b"UC", b"UN", b"UR", b"UT"}
    end = min(len(data), 132 + 65536)  # Scan header region only
    parsed_count = 0

    while pos + 8 <= end and parsed_count < 200:
        group, element = struct.unpack_from("<HH", data, pos)
        # Stop at PixelData
        if (group, element) == (0x7FE0, 0x0010):
            metadata["has_pixel_data"] = True
            break
        vr = data[pos + 4 : pos + 6]
        if vr in long_vrs:
            if pos + 12 > end:
                break
            length = struct.unpack_from("<I", data, pos + 8)[0]
            val_start = pos + 12
        else:
            if not vr.isalpha():
                # Likely implicit VR fallback — stop cleanly
                break
            length = struct.unpack_from("<H", data, pos + 6)[0]
            val_start = pos + 8

        if length == 0xFFFFFFFF or val_start + length > len(data):
            break

        raw_val = data[val_start : val_start + length]
        if (group, element) in SAFE_DICOM_TAGS:
            name = SAFE_DICOM_TAGS[(group, element)]
            if vr in (b"US", b"SS") and length == 2:
                val: Any = struct.unpack("<H" if vr == b"US" else "<h", raw_val)[0]
            elif vr in (b"UL", b"SL") and length == 4:
                val = struct.unpack("<I" if vr == b"UL" else "<i", raw_val)[0]
            else:
                text = raw_val.decode("ascii", errors="ignore").strip("\x00 ").strip()
                if name == "SeriesInstanceUID" and text:
                    # Hash UID for privacy correlation without leaking hospital OID/timestamp
                    val = "UID-" + hashlib.sha256(text.encode()).hexdigest()[:16]
                else:
                    val = text
            if val != "":
                metadata[name] = val

        pos = val_start + length
        parsed_count += 1

    return metadata


def extract_dicom_metadata_safe(data: bytes) -> Dict[str, Any]:
    """Use pydicom if installed; otherwise fall back to safe pure-Python Part 10 parser."""
    try:
        import pydicom  # type: ignore

        ds = pydicom.dcmread(io.BytesIO(data), stop_before_pixels=True, force=True)
        meta: Dict[str, Any] = {
            "parser": "pydicom",
            "privacy_stripped_tags": SENSITIVE_DICOM_TAGS_STRIPPED,
        }
        for (_, _), key in SAFE_DICOM_TAGS.items():
            if hasattr(ds, key):
                val = str(getattr(ds, key)).strip()
                if key == "SeriesInstanceUID" and val:
                    val = "UID-" + hashlib.sha256(val.encode()).hexdigest()[:16]
                if val:
                    meta[key] = val
        return meta
    except Exception:
        return _parse_dicom_pure_python(data)


def extract_pdf_preview_and_text(data: bytes) -> Dict[str, Any]:
    """Inspect PDF page count, embedded images, and text snippet using pypdf."""
    result: Dict[str, Any] = {"page_count": 0, "embedded_image_count": 0, "text_preview": ""}
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        result["page_count"] = len(reader.pages)
        img_count = 0
        texts: List[str] = []
        for idx, page in enumerate(reader.pages[:5]):
            try:
                img_count += len(list(page.images))
            except Exception:
                pass
            if idx < 2:
                try:
                    t = page.extract_text() or ""
                    if t.strip():
                        texts.append(t.strip()[:600])
                except Exception:
                    pass
        result["embedded_image_count"] = img_count
        result["text_preview"] = "\n".join(texts)[:1000]
    except Exception as exc:
        result["parse_warning"] = f"PDF inspection limited: {exc}"
    return result


def encrypt_and_store_file(data: bytes, scan_id: str, index: int = 0) -> Tuple[str, str, str]:
    """Encrypt bytes using AES-256-GCM and save to private storage directory."""
    key = settings.encryption_key_bytes
    cipher = AES.new(key, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(data)

    rel_name = f"{scan_id}_{index:04d}.enc"
    full_path = settings.upload_dir / rel_name
    full_path.write_bytes(ciphertext)
    return str(full_path), cipher.nonce.hex(), tag.hex()


def decrypt_stored_file(path_str: str, iv_hex: str, tag_hex: str) -> bytes:
    """Decrypt a stored AES-256-GCM file into memory."""
    full_path = Path(path_str)
    if not full_path.exists():
        raise FileNotFoundError("Stored medical file is unavailable.")
    ciphertext = full_path.read_bytes()
    cipher = AES.new(
        settings.encryption_key_bytes, AES.MODE_GCM, nonce=bytes.fromhex(iv_hex)
    )
    return cipher.decrypt_and_verify(ciphertext, bytes.fromhex(tag_hex))


def render_preview_image_bytes(data: bytes, ext: str) -> Optional[Tuple[bytes, str]]:
    """Return displayable PNG/JPEG bytes for viewing original scan alongside report."""
    if ext in ALLOWED_IMAGE_EXTS:
        media = "image/png" if ext == ".png" else "image/jpeg"
        return data, media
    if ext in ALLOWED_DICOM_EXTS:
        try:
            import numpy as np
            import pydicom  # type: ignore

            ds = pydicom.dcmread(io.BytesIO(data), force=True)
            arr = ds.pixel_array.astype("float32")
            arr = arr - arr.min()
            denom = arr.max() if arr.max() > 0 else 1.0
            arr = (arr / denom * 255.0).clip(0, 255).astype("uint8")
            if arr.ndim == 3:
                arr = arr[arr.shape[0] // 2]
            img = Image.fromarray(arr).convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue(), "image/png"
        except Exception:
            return None
    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            for page in reader.pages[:2]:
                for img in page.images:
                    if img.data:
                        return img.data, "image/png"
        except Exception:
            return None
    return None


def validate_upload_file(filename: str, data: bytes) -> Dict[str, Any]:
    """Full validation pipeline for a single uploaded medical file."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported format '{ext}'. Accepted: JPG, JPEG, PNG, DICOM (.dcm), PDF."
        )
    if len(data) > settings.max_upload_bytes:
        raise ValueError(
            f"File exceeds maximum allowed size of {settings.max_upload_mb} MB."
        )
    ok, mime_or_err = detect_magic_type(data, ext)
    if not ok:
        raise ValueError(mime_or_err)

    sha256 = hashlib.sha256(data).hexdigest()
    return {
        "safe_filename": safe_name,
        "ext": ext,
        "mime_type": mime_or_err,
        "size_bytes": len(data),
        "sha256": sha256,
    }


def make_series_id(files_meta: List[Dict[str, Any]]) -> str:
    """Group multi-slice CT uploads using DICOM SeriesInstanceUID when present."""
    for fm in files_meta:
        uid = fm.get("dicom_metadata", {}).get("SeriesInstanceUID")
        if uid:
            return str(uid)
    return "SER-" + uuid.uuid4().hex[:12].upper()
