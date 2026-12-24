"""Object-level authorization helpers for patient and report resources."""
import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.patient_repository import PatientRepository
from app.repositories.report_repository import ReportRepository

PRIVILEGED_ROLES = frozenset({"clinician", "researcher", "admin"})


async def ensure_patient_access(
    db: AsyncSession,
    current_user: User,
    patient_id: uuid.UUID,
):
    """Return a patient only when the current user may access that record."""
    patient = await PatientRepository(db).get_by_id(patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    if current_user.role == "patient":
        if patient.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied.")
    elif current_user.role not in PRIVILEGED_ROLES:
        raise HTTPException(status_code=403, detail="Access denied.")
    return patient


async def get_authorized_report(
    db: AsyncSession,
    current_user: User,
    report_id: uuid.UUID,
):
    """Return a report only after enforcing access to its owning patient."""
    report = await ReportRepository(db).get_by_id(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    await ensure_patient_access(db, current_user, report.patient_id)
    return report
