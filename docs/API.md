# MediScan AI — REST API Reference

Base URL (dev): `http://localhost:8000`
Interactive OpenAPI Docs: `http://localhost:8000/docs`

Authentication: Bearer JWT (`Authorization: Bearer <access_token>`)

---

## System
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/system/health` | Public | Liveness check |
| `GET` | `/api/system/status` | Public | Honest AI model & external integration status |
| `POST` | `/api/system/contact` | Public | Submit Contact Us message |

## Authentication & Profile
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/auth/register` | Public | Register as `patient`, `doctor`, or `hospital` (email or mobile) |
| `POST` | `/api/auth/login` | Public | Login using email or mobile + password |
| `GET` | `/api/auth/me` | Bearer | Current user and role-specific profile |
| `PUT` | `/api/auth/patient-profile` | Bearer | Update patient history & DPDP privacy preferences |
| `GET` | `/api/auth/consent-logs` | Bearer | Fetch user's immutable consent history |

## Medical Scans & AI Pipeline
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/scans/demo/synthetic` | Public | Built-in synthetic educational workflow example |
| `POST` | `/api/scans/upload` | Bearer | Multipart upload (single image, DICOM, PDF, or multi-slice CT series); runs modular pipeline |
| `GET` | `/api/scans` | Bearer | List scans (own for patient, consented-shared for doctor, all for admin) |
| `GET` | `/api/scans/{scan_id}` | RBAC | Fetch scan metadata, technical quality metrics, summaries & doctor review |
| `GET` | `/api/scans/{scan_id}/image` | RBAC | Decrypt & serve original image preview |
| `GET` | `/api/scans/{scan_id}/pdf` | RBAC | Generate & download structured PDF 1.4 medical report |
| `DELETE` | `/api/scans/{scan_id}` | Owner/Admin | Delete encrypted files and report record |

## Doctors & Clinical Reviews
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/doctors` | Public | Search/filter doctors (`q`, `specialization`, `city`, `hospital`, `max_fee`, `online`, `offline`, `verified_only`) |
| `GET` | `/api/doctors/recommend` | Public | Non-diagnostic specialty suggestions from modality/region |
| `GET` | `/api/doctors/{doctor_id}` | Public | Full doctor profile & timings |
| `GET/PUT` | `/api/doctors/me/profile` | Doctor | Read/update own doctor profile & availability |
| `POST` | `/api/doctors/reports/{scan_id}/review` | Doctor (Consented) | Save independent observations & final clinical assessment |

## Hospitals / Diagnostic Centres
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/hospitals` | Public | List hospitals and diagnostic centres |
| `GET` | `/api/hospitals/dashboard` | Hospital | Affiliated doctors, referrals & stats |
| `PUT` | `/api/hospitals/slots` | Hospital | Update available facility slots |

## Appointments
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/appointments` | Bearer | Book appointment (generates `MS-YYYY-XXXX`) |
| `GET` | `/api/appointments` | Bearer | List role-scoped appointments |
| `PATCH` | `/api/appointments/{id}/status` | RBAC | Transition status (`Pending`, `Confirmed`, `Rescheduled`, `Completed`, `Cancelled`) |

## Secure Sharing & WhatsApp Cloud API
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/sharing/links` | Bearer | Create expiring share link (requires `explicit_consent: true`) |
| `GET` | `/api/sharing/links` | Bearer | List user's share links |
| `DELETE` | `/api/sharing/links/{id}` | Owner/Admin | Immediately revoke a share link |
| `GET` | `/api/sharing/access/{token}` | Token | Resolve time-limited de-identified shared report |
| `POST` | `/api/sharing/whatsapp/prepare` | Bearer | Preview consultation message + privacy-safe `wa.me` draft |
| `POST` | `/api/sharing/whatsapp/send` | Bearer | Attempt send via official WhatsApp Business Cloud API (requires consent) |

## Administration
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/admin/overview` | Admin | KPIs, chart breakdowns & AI system monitor |
| `GET` | `/api/admin/users` | Admin | List platform users |
| `PATCH` | `/api/admin/users/{id}/toggle-active` | Admin | Suspend/activate account |
| `GET` | `/api/admin/doctors` | Admin | List doctors & verification statuses |
| `PATCH` | `/api/admin/doctors/{id}/verify` | Admin | Verify, reject, or reset doctor credentials |
| `GET` | `/api/admin/audit-logs` | Admin | Recent security audit trail |
| `GET/PATCH` | `/api/admin/complaints` | Admin | Manage user complaints |
| `GET` | `/api/admin/contact-messages` | Admin | View Contact Us submissions |

## Notifications & Support
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/notifications` | Bearer | List user notifications |
| `PATCH` | `/api/notifications/{id}/read` | Bearer | Mark notification read |
| `POST` | `/api/notifications/read-all` | Bearer | Mark all notifications read |
| `POST` | `/api/notifications/complaints` | Bearer | Submit a complaint |
