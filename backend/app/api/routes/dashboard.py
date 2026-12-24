"""Aggregated dashboard metrics endpoint with per-user data scoping."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.dependencies import get_db, get_current_active_user
from app.core.authorization import PRIVILEGED_ROLES
from app.models.user import User
from app.models.patient import Patient
from app.models.report import LaboratoryReport
from app.models.consistency_result import ConsistencyResult
from app.models.risk_result import RiskResult

router = APIRouter()


@router.get("")
async def get_dashboard_metrics(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    is_clinician = current_user.role in PRIVILEGED_ROLES
    if not is_clinician and current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Access denied.")

    patient_filter = Patient.user_id == current_user.id
    patient_count_stmt = select(func.count(Patient.id))
    report_count_stmt = (
        select(func.count(LaboratoryReport.id))
        .join(Patient, LaboratoryReport.patient_id == Patient.id)
    )
    recent_stmt = select(LaboratoryReport).join(
        Patient, LaboratoryReport.patient_id == Patient.id
    )

    if not is_clinician:
        patient_count_stmt = patient_count_stmt.where(patient_filter)
        report_count_stmt = report_count_stmt.where(patient_filter)
        recent_stmt = recent_stmt.where(patient_filter)

    patient_count = (await db.execute(patient_count_stmt)).scalar() or 0
    report_count = (await db.execute(report_count_stmt)).scalar() or 0
    recent_stmt = recent_stmt.order_by(LaboratoryReport.created_at.desc()).limit(5)
    recent_reports = (await db.execute(recent_stmt)).scalars().all()

    consistency_stmt = (
        select(ConsistencyResult)
        .join(LaboratoryReport, ConsistencyResult.report_id == LaboratoryReport.id)
        .join(Patient, LaboratoryReport.patient_id == Patient.id)
    )
    risk_stmt = (
        select(RiskResult)
        .join(LaboratoryReport, RiskResult.report_id == LaboratoryReport.id)
        .join(Patient, LaboratoryReport.patient_id == Patient.id)
        .where(RiskResult.is_flagged.is_(True))
    )
    if not is_clinician:
        consistency_stmt = consistency_stmt.where(patient_filter)
        risk_stmt = risk_stmt.where(patient_filter)

    latest_consistency = (
        await db.execute(
            consistency_stmt.order_by(ConsistencyResult.created_at.desc()).limit(1)
        )
    ).scalar_one_or_none()
    flagged = (
        await db.execute(risk_stmt.order_by(RiskResult.created_at.desc()).limit(5))
    ).scalars().all()

    return {
        "total_patients": patient_count,
        "total_reports": report_count,
        "avg_consistency_score": round(
            latest_consistency.consistency_score or 0.0, 2
        ) if latest_consistency else 0.0,
        "avg_reliability_score": round(
            latest_consistency.reliability_score or 0.0, 2
        ) if latest_consistency else 0.0,
        "recent_reports": [
            {
                "id": report.id,
                "filename": report.original_filename,
                "status": report.processing_status,
                "created_at": report.created_at
            }
            for report in recent_reports
        ],
        "flagged_risk_indicators": [
            {
                "id": item.id,
                "category": item.risk_category_name,
                "score": item.normalized_score,
                "explanation": item.explanation
            }
            for item in flagged
        ]
    }
