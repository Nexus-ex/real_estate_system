"""5-Category Property Risk Assessment Engine (Legal, Financial, Structural, Location, Investment)."""

from __future__ import annotations

from typing import Any, Dict, List


def assess_risks(
    inputs: Dict[str, Any],
    financial_res: Dict[str, Any],
    affordability_res: Dict[str, Any],
    valuation_res: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Evaluate risks across 5 categories. Never assign 'Low' to an unverified risk
    when evidence is missing — use 'Unknown / Unverified'.
    """
    categories: Dict[str, Dict[str, Any]] = {}

    # 1. Legal Risk
    legal_factors: List[str] = []
    legal_level = "Low"
    if inputs.get("pending_litigation") or inputs.get("has_encumbrance_or_lien"):
        legal_level = "Critical"
        legal_factors.append("Pending litigation or active encumbrance/lien reported.")
    elif inputs.get("unauthorized_construction") or inputs.get("zoning_compliant") is False:
        legal_level = "Critical"
        legal_factors.append("Unauthorized construction or zoning non-compliance.")
    elif inputs.get("ownership_verified") is False:
        legal_level = "High"
        legal_factors.append("Ownership documents have not been verified.")
    elif inputs.get("ownership_verified") is None:
        legal_level = "Unknown / Unverified"
        legal_factors.append("Ownership verification status was not provided; cannot confirm safe title.")
    else:
        legal_factors.append("User reports ownership documents verified (formal lawyer/registry check still advised).")

    categories["Legal"] = {"level": legal_level, "factors": legal_factors}

    # 2. Financial Risk
    fin_factors: List[str] = []
    fin_level = "Low"
    if inputs.get("asking_price") and inputs.get("max_budget") and float(inputs["asking_price"]) > float(inputs["max_budget"]) and not inputs.get("financing_required"):
        fin_level = "Critical"
        fin_factors.append("Asking price exceeds maximum budget with no financing.")
    elif affordability_res.get("financial_stress_risk") == "High" or (financial_res.get("annual_cash_flow") is not None and financial_res["annual_cash_flow"] < 0):
        fin_level = "High"
        fin_factors.append("High debt-service stress or negative annual cash flow.")
    elif valuation_res.get("price_to_market_ratio") and valuation_res["price_to_market_ratio"] > 1.15:
        fin_level = "Moderate"
        fin_factors.append("Asking price is >15% above estimated market comparables.")
    elif inputs.get("asking_price") is None and inputs.get("monthly_rent") is None:
        fin_level = "Unknown / Unverified"
        fin_factors.append("Insufficient pricing/income data to assess financial risk.")
    else:
        fin_factors.append("No severe financial stress indicators detected from provided figures.")

    categories["Financial"] = {"level": fin_level, "factors": fin_factors}

    # 3. Structural Risk
    struct_factors: List[str] = []
    struct_level = "Low"
    if inputs.get("structural_cracks_or_foundation") or inputs.get("severe_dampness_or_leakage"):
        struct_level = "High"
        struct_factors.append("Structural cracks, foundation issues, or severe dampness/leakage reported.")
    elif inputs.get("building_condition") in ("Poor", "Needs Major Repair"):
        struct_level = "High"
        struct_factors.append("Building condition is Poor / Needs Major Repair.")
    elif inputs.get("building_condition") in ("Fair", "Needs Minor Repair"):
        struct_level = "Moderate"
        struct_factors.append("Building condition is Fair; routine maintenance/repairs likely.")
    elif inputs.get("building_condition") is None and "Plot" not in str(inputs.get("property_subtype", "")) and "Land" not in str(inputs.get("property_subtype", "")):
        struct_level = "Unknown / Unverified"
        struct_factors.append("Building condition not provided; physical inspection status unknown.")
    else:
        struct_factors.append("No major structural defects reported.")

    categories["Structural"] = {"level": struct_level, "factors": struct_factors}

    # 4. Location Risk
    loc_factors: List[str] = []
    loc_level = "Low"
    if inputs.get("flood_or_hazard_zone"):
        loc_level = "High"
        loc_factors.append("Property is in a reported flood, seismic, or environmental hazard zone.")
    elif inputs.get("infrastructure_complete") is False:
        loc_level = "Moderate"
        loc_factors.append("Area infrastructure or utilities are incomplete.")
    elif not inputs.get("city") or inputs.get("infrastructure_complete") is None:
        loc_level = "Unknown / Unverified"
        loc_factors.append("Location or infrastructure verification details are incomplete (external map/GIS data unavailable).")
    else:
        loc_factors.append("User reports completed infrastructure and no hazard exposure (labeled user-provided).")

    categories["Location"] = {"level": loc_level, "factors": loc_factors}

    # 5. Investment Risk
    inv_factors: List[str] = []
    inv_level = "Low"
    if (inputs.get("vacancy_rate_pct") or 0) > 15:
        inv_level = "High"
        inv_factors.append("High vacancy rate assumption (>15%) threatens income stability.")
    elif (inputs.get("expected_appreciation_pct") or 0) > 25:
        inv_level = "Moderate"
        inv_factors.append("Aggressive appreciation expectation (>25%/yr) increases downside sensitivity.")
    elif not financial_res.get("calculable"):
        inv_level = "Unknown / Unverified"
        inv_factors.append("Rental/investment figures insufficient to quantify investment risk.")
    else:
        inv_factors.append("Investment metrics evaluated within normal operating assumptions.")

    categories["Investment"] = {"level": inv_level, "factors": inv_factors}

    # Overall Risk Level (highest severity across known categories, or Unknown if most unknown)
    rank = {"Critical": 4, "High": 3, "Moderate": 2, "Low": 1, "Unknown / Unverified": 0}
    max_cat = max(categories.values(), key=lambda c: rank.get(c["level"], 0))
    unknown_count = sum(1 for c in categories.values() if c["level"] == "Unknown / Unverified")

    if rank[max_cat["level"]] >= 3:
        overall = max_cat["level"]
    elif unknown_count >= 3:
        overall = "Unknown / Unverified"
    else:
        overall = max_cat["level"]

    return {
        "overall_risk": overall,
        "has_critical_or_high_risk": overall in ("Critical", "High"),
        "categories": categories,
    }
