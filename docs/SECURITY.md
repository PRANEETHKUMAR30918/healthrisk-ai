# Security Architecture & Data Privacy

## Authentication and account provisioning

- JWT access tokens are signed with the configured HMAC algorithm.
- Passwords are hashed with bcrypt. Registration requires at least 12 characters and rejects passwords exceeding bcrypt's 72-byte input limit.
- Public self-service registration always creates a `patient` account. A request cannot choose its own role.
- `clinician`, `researcher`, and `admin` accounts must be provisioned by an operator using `backend/scripts/provision_staff_user.py`. No shared/default clinician credentials are seeded at application startup. Previously created `doctor@healthrisk.ai` and `demo@healthrisk.ai` accounts are deactivated at startup.
- Operators must review any other privileged accounts created before this change; their original registration path may have allowed self-selected roles.
- Disabled accounts are rejected during authentication.

## Authorization

- Patient accounts can access only patient records linked to their own user ID.
- Report upload, listing, retrieval, extraction, correction, analysis, baseline, consistency, risk, summary, dashboard, and biomarker-trend operations enforce patient-level scoping.
- Only trusted staff roles can create or delete patient records or access the clinical multi-patient view.
- Client-side role checks are not treated as an authorization boundary; the API performs the checks.

## Upload safety

- Uploads are streamed in bounded chunks rather than loaded fully into memory.
- The configured maximum file size is enforced while streaming.
- The declared extension must be supported and the leading file signature must match PDF, PNG, or JPEG content.
- Files are stored with generated names. Temporary partial files are removed on validation or persistence failures.

## Deployment configuration

- Set `ENVIRONMENT=production`, a unique `SECRET_KEY` of at least 32 characters, `DEBUG=false`, and explicit non-wildcard CORS origins.
- Production startup rejects missing/weak signing keys and wildcard CORS.
- Docker Compose requires explicit `SECRET_KEY` and `POSTGRES_PASSWORD`; no predictable fallback database or JWT secrets are supplied.
- Never commit `.env`, real patient records, uploaded reports, or production credentials.

## Sensitive data and audit

- Registration and login events are recorded through the audit repository. Manual extraction corrections store the correcting user ID on the corrected result.
- Upload and analysis audit coverage should be expanded before production use.
- Avoid logging report contents, passwords, access tokens, or unnecessary personal health information.
- Synthetic data should be used for demonstrations and tests. Real patient data requires a separate privacy, consent, retention, and regulatory review.
