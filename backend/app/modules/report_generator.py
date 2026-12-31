"""Module 12: Pure-Python PDF Report Generator (spec-compliant PDF 1.4, zero extra font deps)."""

from __future__ import annotations

import textwrap
from datetime import datetime, timezone
from typing import Any, Dict, List


def _pdf_escape(text: str) -> str:
    # Keep PDF strings safe ASCII/Latin-1
    cleaned = (
        text.replace("—", "-")
        .replace("–", "-")
        .replace("×", "x")
        .replace("→", "->")
        .replace("•", "*")
        .replace("₹", "INR ")
    )
    cleaned = cleaned.encode("latin-1", errors="replace").decode("latin-1")
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pdf_from_pages(pages_commands: List[str]) -> bytes:
    """Assemble a valid PDF 1.4 document with Helvetica & Helvetica-Bold fonts."""
    objects: List[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    # 1: Catalog placeholder, 2: Pages placeholder
    add_obj(b"")
    add_obj(b"")
    font_regular_id = add_obj(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    )
    font_bold_id = add_obj(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"
    )

    page_ids: List[int] = []
    for cmd_stream in pages_commands:
        stream_bytes = cmd_stream.encode("latin-1", errors="replace")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)


def generate_medical_report_pdf(report_data: Dict[str, Any]) -> bytes:
    """Render a clean, structured multi-page PDF medical report."""
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines_with_style: List[tuple[str, str, int, tuple[float, float, float]]] = []

    def add_heading(text: str):
        lines_with_style.append(("", "F1", 10, (0.2, 0.2, 0.2)))
        lines_with_style.append((text, "F2", 12, (0.04, 0.32, 0.56)))

    def add_kv(key: str, value: str):
        wrapped = textwrap.wrap(f"{key}: {value}", width=92) or [f"{key}: -"]
        for i, line in enumerate(wrapped):
            lines_with_style.append((line, "F2" if i == 0 and len(line) < 60 else "F1", 10, (0.12, 0.16, 0.22)))

    def add_para(text: str, color=(0.15, 0.2, 0.25)):
        for raw_para in text.split("\n"):
            if not raw_para.strip():
                lines_with_style.append(("", "F1", 8, color))
                continue
            for line in textwrap.wrap(raw_para, width=94):
                lines_with_style.append((line, "F1", 9, color))

    # Disclaimer banner at top
    if report_data.get("is_synthetic_example"):
        add_para(
            "SYNTHETIC EDUCATIONAL EXAMPLE - NOT A REAL PATIENT SCAN OR CLINICAL DIAGNOSIS",
            color=(0.75, 0.25, 0.05),
        )
    add_para(
        "IMPORTANT MEDICAL DISCLAIMER: This MediScan AI report is preliminary clinical decision-support "
        "and patient education information only. It is NOT a confirmed diagnosis and must be reviewed by a qualified doctor.",
        color=(0.68, 0.15, 0.15),
    )

    add_heading("1. Report & Patient Identification")
    add_kv("Report ID", str(report_data.get("report_id", "-")))
    add_kv("Scan ID", str(report_data.get("scan_id", "-")))
    add_kv("Patient Reference", str(report_data.get("patient_name", "-")))
    add_kv("Generated At", generated_at)
    add_kv("Original Filename", str(report_data.get("original_filename", "-")))

    add_heading("2. Imaging Modality & Technical Quality")
    add_kv("Detected Modality", str(report_data.get("detected_modality", "-")))
    add_kv("Anatomical Region", str(report_data.get("anatomical_region", "-")))
    add_kv("Slice Count", str(report_data.get("slice_count", 1)))
    quality = report_data.get("quality", {}) or {}
    add_kv("Technical Quality Status", str(quality.get("status", "unavailable")))
    metrics = quality.get("metrics", {}) or {}
    if metrics:
        add_kv(
            "Technical Metrics",
            ", ".join(f"{k}={v}" for k, v in metrics.items() if v is not None),
        )

    add_heading("3. AI Model Status & Preliminary Observations")
    add_kv("Model Status", str(report_data.get("model_status", "not_configured")))
    add_kv("Model Name", str(report_data.get("model_name", "Unconfigured")))
    add_kv("Urgency Flag", str(report_data.get("urgency_level", "unknown")).upper())
    findings = report_data.get("findings", []) or []
    if findings:
        for f in findings:
            add_para(f"* {f.get('label')} ({f.get('region', '-')}) — {f.get('note', '')}")
    else:
        add_para(
            "* No automated abnormality findings were generated (model unconfigured, unsupported file, or no thresholded signals)."
        )

    add_heading("4. Simple Patient Summary")
    add_para(str(report_data.get("simple_summary", "")))

    add_heading("5. Professional Medical Summary")
    add_para(str(report_data.get("professional_summary", "")))

    add_heading("6. Limitations & Recommended Next Steps")
    for lim in (report_data.get("limitations", []) or [])[:8]:
        add_para(f"* {lim}")
    for step in (report_data.get("recommended_next_steps", []) or [])[:6]:
        add_para(f"-> {step}")

    add_heading("7. Independent Doctor Review")
    add_kv("Doctor Review Status", str(report_data.get("doctor_review_status", "pending_review")))
    if report_data.get("doctor_observations"):
        add_kv("Doctor Observations", str(report_data.get("doctor_observations")))
    if report_data.get("doctor_final_assessment"):
        add_kv("Doctor Final Assessment", str(report_data.get("doctor_final_assessment")))
    if not report_data.get("doctor_final_assessment"):
        add_para("Awaiting independent review by a qualified radiologist or physician.")

    # Paginate cleanly
    pages: List[str] = []
    cur_cmds: List[str] = []
    page_num = 1

    def start_page():
        nonlocal cur_cmds
        cur_cmds = [
            "0.04 0.36 0.62 rg 0 792 595 50 re f",
            "0.05 0.58 0.56 rg 0 786 595 6 re f",
            "1 1 1 rg BT /F2 18 Tf 40 812 Td (MediScan AI - Preliminary Medical Imaging Report) Tj ET",
            "0.85 0.94 0.98 rg BT /F1 9 Tf 40 798 Td (Clinical Decision-Support & Patient Education System | Not an Autonomous Diagnosis) Tj ET",
        ]

    def finish_page():
        cur_cmds.append(
            f"0.45 0.5 0.55 rg BT /F1 8 Tf 40 24 Td (MediScan AI | Confidential Medical Record | Page {page_num} | Generated {generated_at}) Tj ET"
        )
        pages.append("\n".join(cur_cmds))

    start_page()
    y = 762
    for text, font, size, (r, g, b) in lines_with_style:
        step = size + 5
        if y - step < 48:
            finish_page()
            page_num += 1
            start_page()
            y = 762
        if text:
            cur_cmds.append(
                f"{r:.2f} {g:.2f} {b:.2f} rg BT /{font} {size} Tf 40 {y} Td ({_pdf_escape(text)}) Tj ET"
            )
        y -= step
    finish_page()

    return _build_pdf_from_pages(pages)
