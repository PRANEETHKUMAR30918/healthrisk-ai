"""Engine 3: Prioritized Multi-Test Risk Engine implementation."""
from app.utils.math_utils import normalize_score, clamp
from .models import RiskEngineOutput, RiskCategoryResult, RiskTier, FactorScore
from .rule_loader import RiskRuleLoader, RiskCategoryRule


class MultiTestRiskEngine:
    def __init__(self, rules_dir: str = None):
        self.rule_loader = RiskRuleLoader(rules_dir)

    def analyze(
        self,
        biomarker_values: dict[str, float],
        abnormal_flags: dict[str, bool],
        baseline_deviations: dict[str, float] = None
    ) -> RiskEngineOutput:
        deviations = baseline_deviations or {}
        cat_results = []
        total_sev_weight = 0.0
        weighted_risk_sum = 0.0

        evaluated_category_ids = {
            category.id for category in self.rule_loader.categories
            if any(biomarker_values.get(feature.biomarker) is not None for feature in category.features)
        }

        for category in self.rule_loader.categories:
            result = self._score_category(category, biomarker_values, abnormal_flags, deviations)
            cat_results.append(result)

            # Only categories with at least one measured input contribute to HRI.
            if category.id in evaluated_category_ids:
                total_sev_weight += category.severity_weight
                weighted_risk_sum += result.severity_weighted_score

        overall_hri = (weighted_risk_sum / total_sev_weight) if total_sev_weight > 0 else 0.0
        overall_hri = clamp(overall_hri)
        tier = self._get_tier(overall_hri)

        return RiskEngineOutput(
            overall_health_risk_index=round(overall_hri, 4),
            risk_tier=tier,
            risk_category_results=cat_results
        )

    def _score_category(
        self,
        cat: RiskCategoryRule,
        values: dict[str, float],
        flags: dict[str, bool],
        deviations: dict[str, float]
    ) -> RiskCategoryResult:
        factors = []
        disease_score = 0.0
        measured_features = [feature for feature in cat.features if values.get(feature.biomarker) is not None]
        max_possible_score = sum(feature.weight for feature in measured_features)

        for feature in cat.features:
            val = values.get(feature.biomarker)
            flag = flags.get(feature.biomarker)
            z_score = deviations.get(feature.biomarker, 0.0) if val is not None else 0.0

            # Missing measurements are not treated as normal results.
            if val is None:
                feature_score = 0.0
            elif flag is True:
                feature_score = 1.0
            elif abs(z_score) >= 2.0:
                feature_score = 0.5
            else:
                feature_score = 0.0

            if val is not None:
                disease_score += feature_score * feature.weight

            factors.append(FactorScore(
                biomarker=feature.biomarker,
                value=val,
                abnormal=bool(flag) if val is not None and flag is not None else False,
                weight=feature.weight,
                feature_score=feature_score
            ))

        threshold = cat.alpha_threshold * max_possible_score
        is_flagged = max_possible_score > 0 and disease_score >= threshold and disease_score > 0
        norm_risk = normalize_score(disease_score, max_possible_score) if max_possible_score > 0 else 0.0
        weighted_risk = norm_risk * cat.severity_weight

        contributing = [factor.biomarker for factor in factors if factor.feature_score > 0]
        if contributing:
            expl = (
                f"Measured abnormal findings or significant deviations contributed "
                f"({', '.join(contributing)}). Risk indicator score: {norm_risk:.2f}."
            )
        elif max_possible_score == 0:
            expl = f"Insufficient measured parameters to assess {cat.display_name}."
        else:
            expl = f"No significant abnormalities identified among measured parameters for {cat.display_name}."

        return RiskCategoryResult(
            risk_category_id=cat.id,
            risk_category_name=cat.display_name,
            normalized_score=round(norm_risk, 4),
            severity_weight=cat.severity_weight,
            severity_weighted_score=round(weighted_risk, 4),
            is_flagged=is_flagged,
            contributing_factors=factors,
            explanation=expl
        )

    def _get_tier(self, hri: float) -> RiskTier:
        if hri < 0.20:
            return RiskTier.LOW
        elif hri < 0.40:
            return RiskTier.MILD
        elif hri < 0.65:
            return RiskTier.MODERATE
        else:
            return RiskTier.ELEVATED
