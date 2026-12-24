"""Laboratory report endpoints."""
import uuid
from typing import Optional
from datetime import date

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_current_active_user
from app.core.authorization import PRIVILEGED_ROLES, ensure_patient_access
from app.models.user import User
from app.services.report_service import ReportService
from app.repositories.report_repository import ReportRepository
from app.repositories.patient_repository import PatientRepository
from app.schemas.report import ReportResponse

router = APIRouter()


@router.post("/upload", response_model=ReportResponse, status_code=201)
async def upload_report(
    patient_id: uuid.UUID = Form(...),
    file: UploadFile = File(...),
    report_date: Optional[date] = Form(None),
    lab_name: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    await ensure_patient_access(db, current_user, patient_id)
    service = ReportService(db)
    report = await service.handle_upload(
        patient_id=patient_id,
        file=file,
        report_date=report_date,
        lab_name=lab_name
    )
    return ReportResponse.model_validate(report)


@router.get("", response_model=list[ReportResponse])
async def list_reports(
    patient_id: Optional[uuid.UUID] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    repo = ReportRepository(db)
    if patient_id:
        await ensure_patient_access(db, current_user, patient_id)
        reports = await repo.list_by_patient(patient_id)
    elif current_user.role in PRIVILEGED_ROLES:
        reports = await repo.list_recent(limit=50)
    elif current_user.role == "patient":
        patients = await PatientRepository(db).list_by_user(current_user.id)
        reports = []
        for patient in patients:
            reports.extend(await repo.list_by_patient(patient.id))
        reports.sort(key=lambda item: item.created_at, reverse=True)
        reports = reports[:50]
    else:
        raise HTTPException(status_code=403, detail="Access denied.")
    return [ReportResponse.model_validate(report) for report in reports]


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    from app.core.authorization import get_authorized_report
    report = await get_authorized_report(db, current_user, report_id)
    return ReportResponse.model_validate(report)
