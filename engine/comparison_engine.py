"""Multi-Property Weighted Comparison Engine."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .property_evaluator import PropertyEvaluator
from .recommendation_engine import generate_recommendation


def compare_properties(
    properties: List[Dict[str, Any]],
    custom_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Compare 2+ properties across price, area, yield, cash flow, risk, score, and completeness.
    Never declares an objective winner if outcomes depend on subjective weights or missing critical data.
    """
    if len(properties) < 2:
        return {
            "comparable": False,
            "message": "At least two properties are required for a comparison.",
            "items": [],
        }

    evaluator = PropertyEvaluator()
    evaluated_items: List[Dict[str, Any]] = []

    for idx, prop in enumerate(properties, start=1):
        label = prop.get("label") or f"Property {idx}"
        ev = evaluator.evaluate(prop, custom_weights=custom_weights)
        rec = generate_recommendation(ev)
        fin = ev["financial"]
        evaluated_items.append(
            {
                "label": label,
                "goal": ev["inputs"].get("goal", "Buying"),
                "location": f"{ev['inputs'].get('city', 'N/A')}, {ev['inputs'].get('country', 'N/A')}",
                "property_type": f"{ev['inputs'].get('property_category', '')} - {ev['inputs'].get('property_subtype', '')}",
                "asking_price": ev["inputs"].get("asking_price"),
                "currency": ev["inputs"].get("currency", "Unspecified"),
                "area": f"{ev['inputs'].get('area_value', 'N/A')} {ev['inputs'].get('area_unit', '')}".strip(),
                "gross_yield_pct": fin.get("gross_rental_yield") if fin.get("calculable") else None,
                "net_yield_pct": fin.get("net_rental_yield") if fin.get("calculable") else None,
                "annual_cash_flow": fin.get("annual_cash_flow") if fin.get("calculable") else None,
                "overall_risk": ev["risk"]["overall_risk"],
                "suitability_score": ev["suitability_score"],
                "data_completeness_pct": ev["data_completeness_pct"],
                "confidence_level": ev["confidence_level"],
                "recommendation": rec["decision"],
                "fired_rule_ids": [r["rule_id"] for r in ev["inference"].fired_rules],
                "missing_critical": ev["validation"].missing_critical,
                "evaluation": ev,
            }
        )

    # Determine best match conditionally (never rank solely on gross yield)
    scored = [item for item in evaluated_items if item["suitability_score"] is not None]
    has_missing = any(item["data_completeness_pct"] < 60.0 for item in evaluated_items)

    if not scored:
        best_match = None
        comparison_note = (
            "Insufficient data across properties to compute comparable suitability scores. "
            "Provide missing price, location, and legal details first."
        )
    else:
        scored_sorted = sorted(scored, key=lambda x: x["suitability_score"], reverse=True)
        top = scored_sorted[0]
        if len(scored_sorted) > 1 and abs(top["suitability_score"] - scored_sorted[1]["suitability_score"]) < 3.0:
            best_match = None
            comparison_note = (
                f"'{top['label']}' and '{scored_sorted[1]['label']}' are within 3 points; "
                "the best choice depends on which criteria (location, cash flow, or risk) you weight highest."
            )
        elif has_missing:
            best_match = top["label"]
            comparison_note = (
                f"Conditional Leader: '{top['label']}' leads on current weighted score ({top['suitability_score']}/100), "
                "but one or more properties have incomplete data (<60%), so this ranking is preliminary."
            )
        else:
            best_match = top["label"]
            comparison_note = (
                f"Best Weighted Match: '{top['label']}' scores {top['suitability_score']}/100 "
                f"with overall risk '{top['overall_risk']}' and recommendation '{top['recommendation']}'."
            )

    return {
        "comparable": True,
        "items": evaluated_items,
        "best_match": best_match,
        "comparison_note": comparison_note,
    }
