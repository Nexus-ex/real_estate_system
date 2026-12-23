"""Property Valuation Engine: Comparable Sales, Rental Income, and Cost Approaches."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def estimate_valuation(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Estimate property value using available approaches while clearly distinguishing
    asking price, comparable listings, verified sales, estimated range, and appraisal.
    """
    asking_price = inputs.get("asking_price")
    comparable_prices: List[float] = [
        float(p) for p in (inputs.get("comparable_prices") or []) if p and float(p) > 0
    ]
    market_estimate = inputs.get("market_estimate")
    monthly_rent = inputs.get("expected_rent") or inputs.get("monthly_rent")
    cap_rate_pct = float(inputs.get("market_cap_rate_pct") or 5.5)
    land_val = inputs.get("land_cost")
    build_cost = inputs.get("construction_cost")
    age_years = float(inputs.get("property_age") or 0.0)

    approaches: Dict[str, Any] = {}
    estimates: List[float] = []

    # 1. Comparable Sales Approach
    if comparable_prices:
        avg_comp = sum(comparable_prices) / len(comparable_prices)
        min_comp = min(comparable_prices)
        max_comp = max(comparable_prices)
        approaches["comparable_sales"] = {
            "method": "Comparable Sales Approach",
            "estimated_value": round(avg_comp, 2),
            "range_low": round(min_comp, 2),
            "range_high": round(max_comp, 2),
            "sample_count": len(comparable_prices),
            "source_type": "User-provided comparable sales/listings",
        }
        estimates.append(avg_comp)
    elif market_estimate and float(market_estimate) > 0:
        me = float(market_estimate)
        approaches["comparable_sales"] = {
            "method": "Market Estimate (User-Provided)",
            "estimated_value": round(me, 2),
            "range_low": round(me * 0.90, 2),
            "range_high": round(me * 1.10, 2),
            "sample_count": 0,
            "source_type": "User-provided market estimate (unverified)",
        }
        estimates.append(me)

    # 2. Rental Income Approach
    if monthly_rent and float(monthly_rent) > 0:
        annual_rent = float(monthly_rent) * 12.0
        est_noi = annual_rent * 0.80  # 20% expense/vacancy allowance if opex not itemized
        income_val = est_noi / (cap_rate_pct / 100.0)
        approaches["rental_income"] = {
            "method": "Rental Income Capitalization Approach",
            "estimated_value": round(income_val, 2),
            "assumed_cap_rate_pct": cap_rate_pct,
            "source_type": "Derived from expected rent and assumed cap rate",
        }
        estimates.append(income_val)

    # 3. Cost Approach
    if land_val and float(land_val) > 0:
        b_cost = float(build_cost or 0.0)
        depreciation_factor = max(0.30, 1.0 - min(age_years, 50.0) * 0.012)
        cost_val = float(land_val) + (b_cost * depreciation_factor)
        approaches["cost_approach"] = {
            "method": "Cost Approach (Land + Depreciated Construction)",
            "estimated_value": round(cost_val, 2),
            "depreciation_factor": round(depreciation_factor, 2),
            "source_type": "Derived from user-provided land and construction costs",
        }
        estimates.append(cost_val)

    has_comparable = len(comparable_prices) > 0 or (market_estimate is not None and float(market_estimate) > 0)

    if estimates:
        blended = sum(estimates) / len(estimates)
        low = min(estimates) * (0.95 if has_comparable else 0.85)
        high = max(estimates) * (1.05 if has_comparable else 1.15)
        price_to_market = (
            round(float(asking_price) / blended, 3) if asking_price and blended > 0 else None
        )
    else:
        blended = None
        low = None
        high = None
        price_to_market = None

    return {
        "has_comparable_data": has_comparable,
        "asking_price": round(float(asking_price), 2) if asking_price else None,
        "estimated_value_midpoint": round(blended, 2) if blended is not None else None,
        "preliminary_range_low": round(low, 2) if low is not None else None,
        "preliminary_range_high": round(high, 2) if high is not None else None,
        "price_to_market_ratio": price_to_market,
        "approaches": approaches,
        "valuation_status": (
            "Preliminary Comparative Estimate"
            if has_comparable
            else "Insufficient Comparable Data — Indicative Range Only"
        ),
        "disclaimer": (
            "This is a preliminary analytical estimate, NOT a licensed property appraisal. "
            "Asking prices, comparable listings, and verified sale prices are distinct."
        ),
    }
