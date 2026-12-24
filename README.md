# HealthRisk AI — Clinical Intelligence Platform

> Research-oriented software for extracting laboratory biomarkers, running analytical engines, and presenting patient-friendly summaries. It is not a medical device and does not provide a diagnosis.

## Features

- PDF and image report extraction using OCR and document parsing
- Configurable biomarker normalization and reference-range rules
- Personalized baseline and physiological consistency analysis
- Multi-test risk indicators and report summaries
- Patient and staff roles with API-side record authorization
- React frontend, FastAPI backend, and SQLAlchemy persistence

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python 3.11, FastAPI, SQLAlchemy |
| Database | SQLite for local development; PostgreSQL for Docker deployment |
| OCR | Tesseract, EasyOCR, pdfplumber |
| Authentication | JWT and bcrypt |

## Local setup (Windows)

1. Install Python 3.11+ and Node.js LTS.
2. Run `setup.bat` from the repository root.
3. Open `http://localhost:5173`.

The setup script creates a local development `.env` with a randomly generated JWT signing key, applies migrations, installs frontend dependencies, and starts the services. Existing `.env` files are not overwritten.

To start the application later, run `start.bat`.

## Account roles

- Public registration creates a **patient** account only.
- Patients can view and manage only their own patient record and reports.
- Staff roles (`clinician`, `researcher`, `admin`) are not self-selectable. An operator must provision staff accounts after database migrations.

From the `backend` directory, set these environment variables and run the provisioning command:

```powershell
$env:STAFF_EMAIL = "clinician@example.com"
$env:STAFF_FULL_NAME = "Clinical Staff"
$env:STAFF_PASSWORD = "use-a-unique-password-of-12-or-more-characters"
$env:STAFF_ROLE = "clinician"
python -m scripts.provision_staff_user
```

Do not use the example password. Use a unique secret and avoid storing it in source control or shared shell history.

## Docker deployment

1. Copy `.env.example` to `.env`.
2. Replace the database password and JWT signing key with unique, strong values.
3. Set `ENVIRONMENT=production`, `DEBUG=false`, and the exact frontend origin in `CORS_ORIGINS`.
4. Run `docker compose up --build`.

Compose intentionally refuses to start when the required secrets are absent. It runs migrations but does not create a default staff account or automatically load synthetic patient data.

## Developer commands

Backend (from `backend`):

```bash
python -m venv venv
# Windows: venv\\Scripts\\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
alembic upgrade head
pytest -q
uvicorn app.main:app --reload --port 8000
```

Frontend (from `frontend`):

```bash
npm install
npm run dev
npm run build
```

API documentation is available at `http://127.0.0.1:8000/docs` while the backend is running.

## Project structure

```
backend/
  app/
    api/          REST routes
    core/         configuration, security, authorization
    engines/      baseline, consistency, and risk engines
    extraction/   document validation and OCR pipeline
    models/       SQLAlchemy models
    repositories/ data access
    services/     business workflows
  scripts/        operator provisioning utilities
  tests/          unit and integration tests
frontend/
  src/            React application
docs/             architecture and security documentation
```

## Limitations and disclaimer

This software is for academic and research use. Automated extraction, reference-range interpretation, and risk indicators require validation against appropriately annotated clinical datasets and review by qualified clinicians before any real-world clinical use. Outputs are not diagnoses and must not be used as the sole basis for medical decisions.
