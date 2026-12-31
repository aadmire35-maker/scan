# MediScan AI — Intelligent X-ray & CT Scan Analysis and Doctor Consultation Platform

> **IMPORTANT MEDICAL SAFETY NOTICE:** MediScan AI is designed strictly as a **clinical decision-support and patient education platform**, NOT as an autonomous diagnostic replacement for a qualified medical professional. When clinically validated AI model weights are not loaded, the platform honestly reports `not_configured` and **never fabricates abnormalities or fake confidence percentages**.

---

## Project Structure

```
d:\scan1\
├── frontend/                  # React 18 + TypeScript + Vite + Tailwind CSS + Chart.js
│   ├── src/
│   │   ├── components/        # Navbar, Footer, DisclaimerBanner, StatusBadge, WhatsAppModal
│   │   ├── context/           # AuthContext (JWT session & RBAC state)
│   │   ├── lib/api.ts         # Typed fetch client
│   │   ├── pages/             # All 19 pages + 4 role dashboards
│   │   ├── types.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts         # Proxies /api -> http://localhost:8000
├── backend/                   # Python FastAPI REST API + SQLAlchemy (SQLite dev / PostgreSQL prod)
│   ├── app/
│   │   ├── main.py            # FastAPI entrypoint, CORS, security headers, rate limiter
│   │   ├── config.py          # Environment config (.env)
│   │   ├── database.py        # SQLAlchemy engine & session
│   │   ├── models.py          # All ORM tables (Users, Scans, Reports, Appointments, ShareLinks, AuditLogs, etc.)
│   │   ├── auth.py            # scrypt password hashing, JWT, RBAC guards, audit logging
│   │   ├── schemas.py         # Pydantic validation schemas
│   │   ├── seed.py            # Synthetic de-identified demo accounts & workflow example
│   │   ├── modules/           # All 12 required modular services
│   │   │   ├── image_upload.py          # 1. Magic-byte validation, safe DICOM stripping, AES-256-GCM encryption
│   │   │   ├── modality_classifier.py   # 2. DICOM tag & image screening modality classifier
│   │   │   ├── image_quality.py         # 3. Real OpenCV/NumPy technical image quality metrics
│   │   │   ├── anatomy_classifier.py    # 4. Anatomical region classifier
│   │   │   ├── xray_analyzer.py         # 5. X-ray PyTorch/MONAI adapter (honest not_configured fallback)
│   │   │   ├── ct_analyzer.py           # 6. CT multi-slice series adapter (never runs 2D CXR model)
│   │   │   ├── findings_uncertainty.py  # 7. Uncertainty, calibration, urgency escalation rules
│   │   │   ├── summary_generator.py     # 8. Simple patient & professional structured summaries
│   │   │   ├── doctor_recommender.py    # 9. Specialty suggestion engine (non-diagnostic)
│   │   │   ├── whatsapp_integration.py  # 10. Official WhatsApp Business Cloud API + safe wa.me draft
│   │   │   ├── appointment_service.py   # 11. Unique appointment IDs & status transition checks
│   │   │   └── report_generator.py      # 12. Built-in spec-compliant PDF 1.4 report generator
│   │   └── routers/           # auth, scans, doctors, hospitals, appointments, sharing, admin, notifications, system
│   ├── schema_postgres.sql    # Production PostgreSQL / Supabase schema with Row-Level Security
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/test_api.py      # 15 end-to-end backend tests
├── docs/API.md                # Full REST API documentation
└── docker-compose.yml         # Optional PostgreSQL + FastAPI deployment
```

---

## Quick Start (Local Development)

### 1. Start the Backend (FastAPI)

```powershell
cd d:\scan1\backend
# (Optional) copy .env.example to .env and customize secrets
Copy-Item .env.example .env
# Install dependencies (most are already preinstalled)
pip install -r requirements.txt
# Run the server (auto-creates SQLite DB & synthetic demo accounts on first start)
uvicorn app.main:app --reload --port 8000
```

- API docs (Swagger UI): `http://localhost:8000/docs`
- Honest AI/Integration status: `http://localhost:8000/api/system/status`

### 2. Start the Frontend (React + Vite)

```powershell
cd d:\scan1\frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## Synthetic Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Patient | `patient@mediscan.demo` | `Patient@123` |
| Doctor (Verified) | `dr.meera@mediscan.demo` | `Doctor@123` |
| Hospital | `hospital@apollo-demo.mediscan.demo` | `Hospital@123` |
| Admin | `admin@mediscan.demo` | `Admin@123` |

*(You can also register new Patient, Doctor, or Hospital accounts directly from `/register` using email or mobile number.)*

---

## Running Tests

```powershell
python d:\scan1\backend\tests\test_api.py
```

---

## Enabling Real Validated AI Models & WhatsApp Cloud API

Edit `backend/.env`:

1. **Validated X-ray / CT Models (PyTorch / MONAI):**
   - Set `MEDISCAN_ENABLE_REAL_MODELS=true`
   - Provide `MEDISCAN_XRAY_MODEL_PATH=/path/to/validated_xray_model.pt` and/or `MEDISCAN_CT_MODEL_PATH=/path/to/validated_ct_bundle`
   - Only enable clinically validated, regulatory-reviewed checkpoints.

2. **Official WhatsApp Business Cloud API (Meta Graph API):**
   - Set `MEDISCAN_WHATSAPP_ENABLED=true`
   - Provide `MEDISCAN_WHATSAPP_PHONE_NUMBER_ID` and `MEDISCAN_WHATSAPP_ACCESS_TOKEN`
   - Messages are never sent without explicit patient consent.

3. **PostgreSQL / Supabase:**
   - Run `backend/schema_postgres.sql` against your database.
   - Set `MEDISCAN_DATABASE_URL=postgresql+psycopg://...`

---

## Security & Privacy Highlights

- **Encryption at Rest:** Uploaded images/DICOMs/PDFs are encrypted with **AES-256-GCM** before storage.
- **DICOM Privacy Stripping:** Sensitive tags (`PatientName`, `PatientID`, `PatientBirthDate`, `InstitutionName`) are stripped automatically.
- **Explicit Consent Logs:** Report sharing, WhatsApp requests, and AI-training opt-in (OFF by default) require explicit consent and write audit/consent logs.
- **Time-Limited Revocable Share Links:** Share URLs use cryptographic 256-bit tokens (stored only as SHA-256 hashes), expire automatically, and can be revoked immediately.
- **RBAC + Rate Limiting:** Every protected endpoint enforces role ownership checks, security headers, and per-IP sliding-window rate limiting.
- **Regulatory Note:** Before real clinical deployment, undergo full clinical validation, DPDP compliance review, and applicable medical device regulatory clearance.
