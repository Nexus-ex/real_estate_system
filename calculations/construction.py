"""Construction & Development Feasibility Engine."""

from __future__ import annotations

from typing import Any, Dict


def assess_construction_feasibility(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate preliminary construction/development costs, margins, and engineering flags."""
    land_cost = float(inputs.get("land_cost") or 0.0)
    construction_cost = float(inputs.get("construction_cost") or 0.0)
    approval_cost = float(inputs.get("approval_cost") or 0.0)
    professional_fees = float(inputs.get("professional_fees") or 0.0)
    utility_costs = float(inputs.get("utility_costs") or 0.0)
    contingency_pct = inputs.get("contingency_pct")
    if contingency_pct is None:
        contingency_pct = 10.0
        contingency_assumed = True
    else:
        contingency_pct = float(contingency_pct)
        contingency_assumed = False

    base_hard_soft = land_cost + construction_cost + approval_cost + professional_fees + utility_costs
    contingency_amount = (construction_cost * (contingency_pct / 100.0))
    total_development_cost = base_hard_soft + contingency_amount

    expected_revenue = inputs.get("expected_selling_price") or inputs.get("market_estimate")
    gross_margin_amount = None
    gross_margin_pct = None
    project_roi_pct = None

    if expected_revenue and float(expected_revenue) > 0 and total_development_cost > 0:
        rev = float(expected_revenue)
        gross_margin_amount = rev - total_development_cost
        gross_margin_pct = (gross_margin_amount / rev) * 100.0
        project_roi_pct = (gross_margin_amount / total_development_cost) * 100.0

    return {
        "calculable": total_development_cost > 0,
        "land_cost": round(land_cost, 2),
        "construction_cost": round(construction_cost, 2),
        "approval_cost": round(approval_cost, 2),
        "professional_fees": round(professional_fees, 2),
        "utility_costs": round(utility_costs, 2),
        "contingency_pct": round(contingency_pct, 2),
        "contingency_assumed": contingency_assumed,
        "contingency_amount": round(contingency_amount, 2),
        "total_development_cost": round(total_development_cost, 2),
        "expected_revenue": round(float(expected_revenue), 2) if expected_revenue else None,
        "gross_development_margin": round(gross_margin_amount, 2) if gross_margin_amount is not None else None,
        "gross_development_margin_pct": round(gross_margin_pct, 2) if gross_margin_pct is not None else None,
        "estimated_project_roi_pct": round(project_roi_pct, 2) if project_roi_pct is not None else None,
        "estimated_completion_months": inputs.get("timeline_months"),
        "engineering_review_required": True,
        "disclaimer": (
            "Preliminary feasibility only. Requires licensed structural engineering, soil testing, "
            "quantity surveying, and municipal/authority regulatory review."
        ),
    }
