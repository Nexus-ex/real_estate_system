"""Property Evaluation & Configurable 0-100 Scoring Engine."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from calculations.affordability import assess_affordability
from calculations.construction import assess_construction_feasibility
from calculations.financial import analyze_investment
from calculations.valuation import estimate_valuation
from data.legal_checklists import get_legal_checklist
from knowledge_base.loader import KnowledgeBaseLoader, get_knowledge_base
from validators.input_validator import InputValidator, ValidationResult
from .inference_engine import InferenceEngine, InferenceResult
from .questioning_engine import get_adaptive_questions
from .risk_engine import assess_risks


class PropertyEvaluator:
    """Orchestrates validation, calculations, risk, inference, and configurable 0-100 scoring."""

    def __init__(self, kb: Optional[KnowledgeBaseLoader] = None) -> None:
        self.kb = kb or get_knowledge_base()
        self.validator = InputValidator()
        self.inference = InferenceEngine(self.kb)

    def evaluate(
        self,
        raw_inputs: Dict[str, Any],
        custom_weights: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        val_res: ValidationResult = self.validator.validate(raw_inputs)
        inputs = dict(val_res.sanitized_data)
        goal = inputs.get("goal", "Buying")

        # Run domain calculation engines
        financial_res = analyze_investment(inputs)
        affordability_res = assess_affordability(inputs)
        valuation_res = estimate_valuation(inputs)
        construction_res = (
            assess_construction_feasibility(inputs)
            if goal in ("Building / Construction", "Developing")
            else {"calculable": False}
        )
        risk_res = assess_risks(inputs, financial_res, affordability_res, valuation_res)
        legal_checklist = get_legal_checklist(
            inputs.get("country"),
            goal=goal,
            property_category=inputs.get("property_category", "Residential"),
        )

        # Compute Data Completeness %
        key_fields = [
            "country",
            "city",
            "property_category",
            "property_subtype",
            "area_value",
            "area_unit",
            "ownership_verified",
            "infrastructure_complete",
        ]
        if goal == "Renting (Tenant)":
            key_fields.extend(["monthly_rent", "max_monthly_rent_budget", "building_condition"])
        elif goal in ("Building / Construction", "Developing"):
            key_fields.extend(["land_cost", "construction_cost", "permits_approved"])
        else:
            key_fields.extend(["asking_price", "building_condition"])
            if goal in ("Buying", "Investing"):
                key_fields.append("max_budget")
            if goal in ("Investing", "Leasing (Landlord)"):
                key_fields.append("expected_rent")

        present = sum(1 for f in key_fields if inputs.get(f) is not None and inputs.get(f) != "")
        completeness_pct = round((present / len(key_fields)) * 100.0, 1)

        # Build unified facts dictionary for the Inference Engine
        facts = dict(inputs)
        facts["data_completeness_pct"] = completeness_pct
        facts["has_comparable_data"] = valuation_res.get("has_comparable_data", False)
        facts["price_to_market_ratio"] = valuation_res.get("price_to_market_ratio")
        facts["has_critical_or_high_risk"] = risk_res.get("has_critical_or_high_risk", False)
        facts["requirement_match_ratio"] = inputs.get("requirement_match_ratio", 0.8)

        if financial_res.get("calculable"):
            facts["gross_rental_yield"] = financial_res.get("gross_rental_yield")
            facts["net_rental_yield"] = financial_res.get("net_rental_yield")
            facts["annual_cash_flow"] = financial_res.get("annual_cash_flow")
            facts["cash_on_cash_return"] = financial_res.get("cash_on_cash_return")
            facts["annual_rental_income"] = financial_res.get("annual_gross_rent")
        else:
            if inputs.get("expected_rent") == 0 or inputs.get("monthly_rent") == 0:
                facts["annual_rental_income"] = 0.0

        if affordability_res.get("calculable"):
            facts["remaining_funds_after_purchase"] = affordability_res.get("remaining_funds_after_purchase")
            facts["dti_housing_ratio"] = affordability_res.get("dti_housing_ratio")
            facts["emergency_reserve_months"] = affordability_res.get("emergency_reserve_months")

        if construction_res.get("calculable"):
            facts["gross_development_margin_pct"] = construction_res.get("gross_development_margin_pct")

        if inputs.get("monthly_rent") and inputs.get("monthly_income") and float(inputs["monthly_income"]) > 0:
            facts["rent_to_income_ratio"] = float(inputs["monthly_rent"]) / float(inputs["monthly_income"])

        # Run Hybrid Inference Engine
        inf_res: InferenceResult = self.inference.forward_chain(facts, goal)
        backward_needed = self.inference.backward_chain_required_facts(goal)

        # Compute Configurable 0-100 Suitability Score
        weights = custom_weights or self.kb.get_scoring_weights(goal)
        category_scores: Dict[str, Optional[float]] = {
            "financial": 80.0 if (inputs.get("asking_price") or inputs.get("monthly_rent")) else None,
            "location": 75.0 if inputs.get("city") else None,
            "condition": 80.0 if inputs.get("building_condition") else None,
            "legal": 85.0 if inputs.get("ownership_verified") is True else (35.0 if inputs.get("ownership_verified") is False else None),
            "requirement_match": round(float(facts.get("requirement_match_ratio", 0.8)) * 100.0, 1),
            "investment": 75.0 if financial_res.get("calculable") else None,
        }

        # Apply rule score adjustments
        for dim, adj in inf_res.score_adjustments.items():
            if dim in category_scores and category_scores[dim] is not None:
                category_scores[dim] = max(0.0, min(100.0, category_scores[dim] + adj))

        unassessed = [k for k, v in category_scores.items() if v is None]
        weighted_sum = 0.0
        active_weight = 0.0
        for dim, w in weights.items():
            if category_scores.get(dim) is not None and w > 0:
                weighted_sum += category_scores[dim] * w
                active_weight += w

        if completeness_pct < 35.0 or active_weight == 0:
            suitability_score = None
        else:
            suitability_score = round(weighted_sum / active_weight, 1)

        if completeness_pct >= 80 and len(unassessed) == 0 and not val_res.ambiguities:
            confidence_level = "High"
        elif completeness_pct >= 60:
            confidence_level = "Moderate"
        elif completeness_pct >= 35:
            confidence_level = "Low (Preliminary)"
        else:
            confidence_level = "Insufficient Data"

        adaptive_questions = get_adaptive_questions(inputs)

        return {
            "inputs": inputs,
            "validation": val_res,
            "financial": financial_res,
            "affordability": affordability_res,
            "valuation": valuation_res,
            "construction": construction_res,
            "risk": risk_res,
            "legal_checklist": legal_checklist,
            "inference": inf_res,
            "backward_required_facts": backward_needed,
            "data_completeness_pct": completeness_pct,
            "category_scores": category_scores,
            "scoring_weights": weights,
            "unassessed_categories": unassessed,
            "suitability_score": suitability_score,
            "confidence_level": confidence_level,
            "adaptive_questions": adaptive_questions,
        }
