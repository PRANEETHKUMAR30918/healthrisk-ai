"""Analysis engine execution and results endpoints."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.dependencies import get_db, get_current_active_user
from app.core.authorization import get_authorized_report
from app.models.user import User
from app.models.health_summary import HealthSummary
from app.services.analysis_service import AnalysisService
from app.repositories.baseline_repository import BaselineRepository
from app.repositories.consistency_repository import ConsistencyRepository
from app.repositories.risk_repository import RiskRepository
from app.repositories.extraction_repository import ExtractionRepository
from app.core.logging import get_logger
from app.utils.math_utils import safe_mean, safe_std
from app.schemas.baseline import BaselineResponse, BaselineResultItem
from app.schemas.consistency import ConsistencyResponse, ConsistencyRuleResultItem
from app.schemas.risk import RiskResponse, RiskCategoryResultItem, ContributingFactorItem
from app.schemas.summary import HealthSummaryResponse, SummarySectionItem

logger = get_logger(__name__)
router = APIRouter()


@router.post("/{report_id}/analyze")
async def run_full_analysis(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    await get_authorized_report(db, current_user, report_id)
    return await AnalysisService(db).run_analysis(report_id)


async def _baseline_stability(
    db: AsyncSession,
    patient_id: uuid.UUID,
    report_id: uuid.UUID,
    items,
) -> float:
    """Recompute the same historical stability measure used by the baseline engine."""
    extraction_repo = ExtractionRepository(db)
    scores = []
    for item in items:
        values = await extraction_repo.get_historical_values(
            patient_id=patient_id,
            canonical_name=item.biomarker_name,
            exclude_report_id=report_id,
        )
        if len(values) >= 2:
            mean_value = safe_mean(values)
            standard_deviation = safe_std(values)
            coefficient = standard_deviation / mean_value if mean_value != 0 else 0.0
            scores.append(max(0.0, 1.0 - min(coefficient, 1.0)))
    return round(safe_mean(scores), 4) if scores else 0.8


@router.get("/{report_id}/baseline", response_model=BaselineResponse)
async def get_baseline_results(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    report = await get_authorized_report(db, current_user, report_id)
    items = await BaselineRepository(db).list_by_report(report_id)
    if not items:
        raise HTTPException(status_code=404, detail="Baseline analysis not found. Run analysis first.")
    return BaselineResponse(
        report_id=report.id,
        patient_id=report.patient_id,
        results=[BaselineResultItem.model_validate(i) for i in items],
        overall_stability=await _baseline_stability(db, report.patient_id, report_id, items),
        timestamp=datetime.now(timezone.utc)
    )


@router.get("/{report_id}/consistency", response_model=ConsistencyResponse)
async def get_consistency_results(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    report = await get_authorized_report(db, current_user, report_id)
    items = await ConsistencyRepository(db).list_by_report(report_id)
    if not items:
        raise HTTPException(status_code=404, detail="Consistency analysis not found. Run analysis first.")
    extraction_items = await ExtractionRepository(db).list_by_report(report_id)
    baseline_items = await BaselineRepository(db).list_by_report(report_id)
    c_score = items[0].consistency_score if items and items[0].consistency_score is not None else 0.0
    r_score = items[0].reliability_score if items and items[0].reliability_score is not None else 0.0
    confidences = [
        item.confidence_score for item in extraction_items
        if item.confidence_score is not None
        and (item.corrected_value if item.is_corrected and item.corrected_value is not None else item.numeric_value) is not None
    ]
    average_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    return ConsistencyResponse(
        report_id=report_id,
        consistency_score=c_score,
        reliability_score=r_score,
        avg_extraction_confidence=round(average_confidence, 4),
        baseline_stability=await _baseline_stability(db, report.patient_id, report_id, baseline_items),
        rule_results=[ConsistencyRuleResultItem.model_validate(i) for i in items],
        disclaimer="Consistency results are automated cross-checks. Not a medical diagnosis."
    )


@router.get("/{report_id}/risk", response_model=RiskResponse)
async def get_risk_results(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    await get_authorized_report(db, current_user, report_id)
    items = await RiskRepository(db).list_by_report(report_id)
    if not items:
        raise HTTPException(status_code=404, detail="Risk analysis not found. Run analysis first.")
    hri = items[0].overall_hri if items[0].overall_hri is not None else 0.0

    tier = "Low risk indicator"
    if hri >= 0.65:
        tier = "Elevated risk indicator — clinical review recommended"
    elif hri >= 0.40:
        tier = "Moderate risk indicator — consider consultation"
    elif hri >= 0.20:
        tier = "Mild risk indicator — monitoring recommended"

    cat_items = []
    for item in items:
        factors = [ContributingFactorItem(**factor) for factor in item.contributing_factors_json]
        cat_items.append(RiskCategoryResultItem(
            risk_category_id=item.risk_category_id,
            risk_category_name=item.risk_category_name,
            normalized_score=item.normalized_score,
            severity_weight=item.severity_weight,
            severity_weighted_score=item.severity_weighted_score,
            is_flagged=item.is_flagged,
            contributing_factors=factors,
            explanation=item.explanation
        ))

    return RiskResponse(
        report_id=report_id,
        overall_health_risk_index=hri,
        risk_tier=tier,
        risk_category_results=cat_items,
        disclaimer="Decision-support risk indicator. Not a clinical diagnosis."
    )


@router.get("/{report_id}/summary", response_model=HealthSummaryResponse)
async def get_health_summary(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    await get_authorized_report(db, current_user, report_id)
    stmt = select(HealthSummary).where(HealthSummary.report_id == report_id)
    res = await db.execute(stmt)
    summary = res.scalar_one_or_none()
    if not summary:
        ext_repo = ExtractionRepository(db)
        extractions = await ext_repo.list_by_report(report_id)
        if extractions:
            try:
                await AnalysisService(db).run_analysis(report_id)
                res = await db.execute(stmt)
                summary = res.scalar_one_or_none()
            except Exception as exc:
                logger.error("Auto-analysis failed for report %s: %s", report_id, exc)

        if not summary:
            raise HTTPException(status_code=404, detail="Health summary not found. Please run analysis first.")

    sections = [SummarySectionItem(**section) for section in summary.summary_sections_json]
    return HealthSummaryResponse(
        report_id=summary.report_id,
        overall_risk_index=summary.overall_risk_index,
        risk_tier=summary.risk_tier,
        summary_sections=sections,
        patient_friendly_text=summary.patient_friendly_text,
        key_findings=summary.key_findings_json,
        recommendations=summary.recommendations_json,
        disclaimer=summary.disclaimer,
        generated_by=summary.generated_by,
        created_at=summary.created_at
    )
