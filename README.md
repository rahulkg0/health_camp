# School Health Camp Management System

A production-ready, mobile-first web application designed for school health camps serving **100–300 students**. Built with **Next.js (TypeScript, Tailwind CSS)**, **FastAPI**, **PostgreSQL**, and **ReportLab**, with strict child-privacy protections and role-based access control.

## Key Features

- **Dual Registration Modes**:
  - **Public QR Self-Registration (`/register`)**: Parents or students scan the camp QR code and submit student details, guardian details, age, class, section, guardian WhatsApp number, and explicit consent. Submissions enter a **pending verification queue** and never automatically become active health records.
  - **Manual Staff Registration (`/dashboard/students`)**: Authorised Student Volunteers, Teachers, or Admins register walk-in students directly.
- **Duplicate Prevention & Unique Camp IDs**: Prevents duplicate registrations by `student_id_code` and matching student identity (`full_name + class + section + guardian_whatsapp`). Generates a unique registration number (e.g., `HC-2026-0001`) and an **opaque, non-PII QR badge** on staff approval.
- **Role-Based Access Control (RBAC)**:
  - `admin`: Full system access, user management, camp settings, encrypted backups, data retention.
  - `teacher`: Verify pending QR registrations, manual registration, consent management, PDF generation, WhatsApp dispatch, CSV/Excel exports, audit logs.
  - `volunteer`: Manual registration, record screening measurements.
  - `healthcare_pro`: Record measurements, complete age- and sex-appropriate clinical reviews, generate PDFs.
- **Pediatric-Safe Health Screening (`/dashboard/screening`)**: Captures height (cm), weight (kg), systolic/diastolic BP, SpO₂ (%), temperature (°C), measurement operator, and professional reviewer. Calculates BMI automatically **without** applying adult diagnostic cutoffs to children.
- **Professional PDF Reports (ReportLab)**: Generates confidential individual PDFs with school branding, student details, vital signs, BMI, screening notes, reviewer credentials, and medical disclaimer. **Never exposed via public URLs or QR codes.**
- **WhatsApp Business Cloud API & Manual Fallback**: Dispatches PDF documents to verified guardian WhatsApp numbers only after active consent and staff approval, with a built-in `wa.me` manual sharing fallback.
- **Analytics, Class-wise Reports & Exports**: Live camp metrics, class/section breakdown, CSV and Excel (`.xlsx`) exports, audit logs, Fernet-encrypted backups, and configurable data retention anonymization.

## Quick Start (Docker Compose)

1. Copy environment variables:
   ```bash
   cp env.example .env
   ```
2. Start PostgreSQL, FastAPI backend (runs Alembic migrations automatically), and Next.js frontend:
   ```bash
   docker compose up --build
   ```
3. Access the application:
   - **Web App**: `http://localhost:3000`
   - **Public QR Registration**: `http://localhost:3000/register`
   - **Staff Login**: `http://localhost:3000/login`
   - **Interactive API Docs (Swagger UI)**: `http://localhost:8000/docs`
   - **ReDoc**: `http://localhost:8000/redoc`

## Demo Staff Accounts (Synthetic Seed Data)

| Role | Username | Password |
| :--- | :--- | :--- |
| Admin | `admin` | `Admin@2026!` |
| Teacher | `teacher1` | `Teacher@2026!` |
| Student Volunteer | `volunteer1` | `Volunteer@2026!` |
| Healthcare Professional | `doctor1` | `Doctor@2026!` |

> Change all default passwords and `SECRET_KEY` before deploying to production.

## Local Development & Automated Tests

### Backend
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -v
```

### Frontend
```bash
cd frontend
npm install
npm run build
```

## Database Migrations (Alembic)

```bash
cd backend
alembic upgrade head
```
