"""Explanation Engine: builds transparent, auditable reasoning traces."""

from __future__ import annotations

from typing import Any, Dict, List


def build_explanation(
    evaluation: Dict[str, Any],
    recommendation: Dict[str, Any],
) -> Dict[str, Any]:
    """Assemble structured explanation covering facts, fired rules, assumptions, and uncertainty."""
    inputs = evaluation["inputs"]
    val = evaluation["validation"]
    inf = evaluation["inference"]
    fin = evaluation["financial"]
    risk = evaluation["risk"]

    supporting_facts: List[str] = []
    if inputs.get("city") or inputs.get("country"):
        supporting_facts.append(
            f"Location (user-provided): {inputs.get('city', 'Unspecified')}, {inputs.get('country', 'Unspecified')}."
        )
    if inputs.get("asking_price"):
        supporting_facts.append(
            f"Asking / Purchase Price: {inputs.get('currency', '')} {float(inputs['asking_price']):,.2f}."
        )
    if fin.get("calculable"):
        supporting_facts.append(
            f"Gross Yield: {fin['gross_rental_yield']}% | Net Yield: {fin['net_rental_yield']}% | "
            f"Annual NOI: {fin['noi']:,.2f} | Annual Cash Flow: {fin['annual_cash_flow']:,.2f}."
        )
    supporting_facts.append(f"Overall Risk Classification: {risk['overall_risk']}.")
    supporting_facts.append(f"Data Completeness: {evaluation['data_completeness_pct']}% ({evaluation['confidence_level']}).")

    assumptions: List[str] = []
    assumptions.extend(fin.get("assumptions", []))
    if evaluation["affordability"].get("closing_costs_estimated"):
        assumptions.append("Closing/transaction costs estimated at 4.0% of purchase price because exact costs were not supplied.")
    if not evaluation["valuation"].get("has_comparable_data"):
        assumptions.append("No verified comparable sales were supplied; market value is unverified.")

    missing_info: List[str] = list(val.missing_critical)
    for sk in inf.skipped_missing_data[:6]:
        missing_info.append(f"Rule {sk['rule_id']} ({sk['name']}) skipped — missing: {', '.join(sk['missing_facts'])}.")

    why_summary = (
        f"Recommendation is '{recommendation['decision']}' "
        f"(Suitability Score: {recommendation['suitability_score'] if recommendation['suitability_score'] is not None else 'N/A'}/100, "
        f"Confidence: {recommendation['confidence_level']}). "
        f"{len(inf.fired_rules)} expert rule(s) fired, overall risk is '{risk['overall_risk']}', "
        f"and {len(inf.skipped_missing_data)} rule(s) could not be evaluated due to missing inputs."
    )

    return {
        "why_summary": why_summary,
        "supporting_facts": supporting_facts,
        "fired_rules_detail": [
            {
                "rule_id": r["rule_id"],
                "name": r["name"],
                "severity": r["severity"],
                "explanation": r["explanation"],
                "recommendation": r["recommendation"],
            }
            for r in inf.fired_rules
        ],
        "conflicts_detected": inf.conflicts_detected,
        "assumptions": assumptions,
        "missing_information": missing_info,
        "contradictions": val.contradictions,
        "ambiguities": val.ambiguities,
    }
