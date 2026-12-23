"""Explainable Recommendation Engine: produces 6 structured decision outcomes + alternatives."""

from __future__ import annotations

from typing import Any, Dict, List


OUTCOMES = [
    "Strongly Suitable",
    "Suitable",
    "Conditionally Suitable",
    "Needs Further Investigation",
    "Not Recommended",
    "Insufficient Information",
]


def generate_recommendation(evaluation: Dict[str, Any]) -> Dict[str, Any]:
    """Derive transparent recommendation, alternatives, and next actions from evaluation."""
    inputs = evaluation["inputs"]
    val = evaluation["validation"]
    inf = evaluation["inference"]
    risk = evaluation["risk"]
    score = evaluation["suitability_score"]
    completeness = evaluation["data_completeness_pct"]
    goal = inputs.get("goal", "Buying")

    fired_actions = {r.get("action") for r in inf.fired_rules}
    critical_fired = [r for r in inf.fired_rules if r.get("severity") == "critical"]
    high_fired = [r for r in inf.fired_rules if r.get("severity") == "high"]

    # Determine Outcome
    if not val.is_valid or completeness < 35.0 or score is None:
        outcome = "Insufficient Information"
    elif "flag_financially_unsuitable" in fired_actions or "flag_critical_legal_risk" in fired_actions or "flag_rent_over_budget" in fired_actions:
        outcome = "Not Recommended"
    elif len(critical_fired) > 0:
        outcome = "Needs Further Investigation"
    elif risk["overall_risk"] in ("Critical", "High") or len(high_fired) > 0 or val.contradictions:
        outcome = "Conditionally Suitable"
    elif completeness < 60.0 or val.ambiguities or risk["overall_risk"] == "Unknown / Unverified":
        outcome = "Needs Further Investigation"
    elif score >= 82.0:
        outcome = "Strongly Suitable"
    elif score >= 65.0:
        outcome = "Suitable"
    elif score >= 50.0:
        outcome = "Conditionally Suitable"
    else:
        outcome = "Not Recommended"

    # Goal-specific strategy notes (e.g., Selling strategy or Rental suitability)
    strategy_notes: List[str] = []
    if goal == "Selling":
        if "recommend_price_reduction" in fired_actions:
            strategy_notes.append("Selling Strategy: Reduce asking price toward verified comparable sales.")
        elif "recommend_pre_sale_improvement" in fired_actions:
            strategy_notes.append("Selling Strategy: Perform targeted cosmetic/maintenance repairs before listing.")
        elif "suggest_hold_and_rent" in fired_actions:
            strategy_notes.append("Selling Strategy: Consider holding and leasing the property for rental yield while awaiting stronger market demand.")
        else:
            strategy_notes.append("Selling Strategy: Proceed with market listing supported by verified documentation and comparable pricing.")

    # Alternatives when budget is insufficient or property is Not Recommended
    alternatives: List[str] = []
    if outcome in ("Not Recommended", "Conditionally Suitable") and "flag_financially_unsuitable" in fired_actions:
        alternatives = [
            "Target a smaller property area or fewer bedrooms in the same locality.",
            "Explore adjacent emerging neighborhoods with lower entry prices.",
            "Evaluate mortgage/bank financing if monthly income comfortably supports debt service.",
            "Delay purchase while accumulating a larger down payment and closing-cost buffer.",
        ]

    # Collect Next Actions
    next_actions: List[str] = []
    for r in inf.fired_rules:
        rec = r.get("recommendation")
        if rec and rec not in next_actions:
            next_actions.append(rec)
    if not next_actions:
        next_actions.append("Verify title documents, conduct an on-site physical inspection, and gather 3–5 local comparables.")

    return {
        "decision": outcome,
        "suitability_score": score,
        "confidence_level": evaluation["confidence_level"],
        "strategy_notes": strategy_notes,
        "alternatives": alternatives,
        "next_actions": next_actions[:8],
    }
