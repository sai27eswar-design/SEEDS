# SEEDS — Student Entrepreneurship and Education Development System

**V.R. Siddhartha Deemed to be University — Campus Innovation & Incubation Portal**

SEEDS is a full-stack campus-to-market innovation management platform built with **FastAPI**, **PyMongo**, **MongoDB Atlas**, **React + TypeScript + Tailwind CSS**, and **Google Gemini AI** (with transparent deterministic fallback).

It digitizes the full campus innovation lifecycle:
**Idea Submission (Seed) → Faculty Review & Lab Access (Sprout) → Prototype Development (Sapling) → MSME/NGO Evaluation & Collaboration (Harvest)**

---

## Project Structure

```text
seeds/
├── backend/
│   ├── alembic/                  # Database migrations
│   ├── app/
│   │   ├── api/v1/               # Modular REST routers (auth, projects, labs, partners, ai, notifications, admin)
│   │   ├── core/                 # Config, SQLAlchemy engine, JWT/bcrypt security, RBAC deps
│   │   ├── db/seed.py            # Pre-seeded V.R. Siddhartha campus projects, labs, equipment & roles
│   │   ├── models/               # 23+ normalized SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic v2 validation schemas
│   │   ├── services/             # AI service, SMTP/Outbox notifications, Audit logging, ID generators
│   │   └── main.py               # FastAPI app + Swagger (/docs)
│   ├── tests/                    # Pytest integration suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/           # Logo, 4-stage LifecycleTracker, DashboardLayout, DemoRoleSwitcher, Modals
│   │   ├── context/              # AuthContext & ToastContext
│   │   ├── pages/                # Public, Student, Faculty/Lab Admin, Partner, Incubation Admin portals
│   │   └── lib/api.ts            # Authenticated API & protected download helper
│   ├── Dockerfile
│   └── package.json
├── database/init.sql             # PostgreSQL extensions setup
├── docker-compose.yml            # PostgreSQL 16 + FastAPI + React/Nginx stack
└── .env.example
```

---

## Demo Login Credentials (Pre-Seeded)

All pre-seeded demo accounts share the password: **`Seeds@2026`**

| Role | Email | Portal Access |
| :--- | :--- | :--- |
| **Student Innovator** | `student@vrsiddhartha.ac.in` | Student Dashboard, 5-step Idea Intake, Tracking, Lab Requests |
| **Student (AgriTech)** | `agri.squad@vrsiddhartha.ac.in` | Student Dashboard (`AI-Based Crop Monitoring`) |
| **Faculty Reviewer** | `faculty@vrsiddhartha.ac.in` | Proposal Review Queue, AI Briefs, Approve/Reject, Teams |
| **Lab Administrator** | `labadmin@vrsiddhartha.ac.in` | Equipment Inventory CRUD, Lab Scheduling, Allocations & Returns |
| **Incubation Admin** | `incubation@vrsiddhartha.ac.in` | Analytics Charts, CSV/PDF Exports, Partner Verification, Audit Logs |
| **MSME Partner** | `msme@vrsiddhartha.ac.in` | IP-Protected Prototype Discovery, 5-Metric Evaluation, Collaborations |
| **NGO Partner** | `ngo@vrsiddhartha.ac.in` | Social Innovation Discovery, Evaluations & Field Pilot Requests |
| **Super Admin** | `superadmin@vrsiddhartha.ac.in` | Full Institutional Administration & Settings |

> **College Presentation Tip:** Use the floating **Quick Role Switcher** in the bottom-right corner of the UI to jump across portals seamlessly during live demos.

---

## Quick Start (Docker Compose with MongoDB Atlas)

1. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
2. Set `MONGODB_URL` to a valid MongoDB Atlas SRV connection string and set `DATABASE_NAME=seeds_database`.
3. Optionally configure `GEMINI_API_KEY` and `SMTP_*` variables inside `.env`.
4. Launch the application:
   ```bash
   docker-compose up --build
   ```
- Frontend UI: http://localhost:5173
- Backend Swagger API Docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

---

## Local Development Setup (Without Docker)

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

> On startup, `app.main` initializes tables and seeds the V.R. Siddhartha campus projects (`BEN CAMPUS`, `BEN Autonomous Assistant Robot`, `Solar-Powered Smart IoT Irrigation`, `Smart Waste Management`, `AI-Based Crop Monitoring`, `Portable Health Monitoring Device`).

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

---

## Running Tests

```bash
cd backend
pytest -v
```

---

## External Integrations & Graceful Fallbacks

- **Google Gemini AI (`GEMINI_API_KEY`)**: Powers Auto-Categorization, Equipment Recommendations, Executive Briefs, and Proposal Improvement checklists. If `GEMINI_API_KEY` is unset, SEEDS transparently uses local keyword & inventory matching and displays a clear fallback notice.
- **SMTP Email (`SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`)**: Sends HTML status emails on project registration, submission, approval, rejection, lab allocation, and partner collaboration. When SMTP is unconfigured, all HTML emails are captured in the **Development Email Outbox** (`/notifications` and `/admin/outbox`) for live inspection.

## Render Deployment

Deploy the backend as a Docker Web Service from `backend/` or from the repository root.

Configure these environment variables in Render:

- `MONGODB_URL`: MongoDB Atlas SRV connection string.
- `DATABASE_NAME=seeds_database`
- `JWT_SECRET_KEY`: a long random production secret.
- `CORS_ORIGINS`: the deployed frontend origin.
- `FRONTEND_URL`: the deployed frontend URL.
- `GEMINI_API_KEY` and optional SMTP variables.
- `PORT`: Render supplies this automatically.

MongoDB Atlas must allow Render outbound network access. Use `/health` as the health-check path.
