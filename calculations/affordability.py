"""Financial Affordability Engine with Conservative, Moderate, and Aggressive scenarios."""

from __future__ import annotations

from typing import Any, Dict
from .financial import compute_mortgage_payment


def assess_affordability(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Assess purchase/loan affordability, LTV, closing costs, reserves, and 3 stress scenarios."""
    price = inputs.get("asking_price")
    max_budget = inputs.get("max_budget")
    down_payment = inputs.get("available_down_payment")
    financing = bool(inputs.get("financing_required", False))
    income = inputs.get("monthly_income")
    expenses = inputs.get("monthly_expenses") or 0.0
    closing_costs = inputs.get("transaction_costs")
    loan_rate = inputs.get("loan_interest_rate")
    loan_term = inputs.get("loan_term_years") or 20.0

    result: Dict[str, Any] = {
        "calculable": False,
        "missing_inputs": [],
        "scenarios": {},
        "disclaimer": (
            "Affordability scenarios (Conservative, Moderate, Aggressive) are illustrative estimates, "
            "not financial advice or lending guarantees."
        ),
    }

    if not price or price <= 0:
        result["missing_inputs"].append("Property price")
        return result

    price = float(price)
    if closing_costs is None:
        # Estimate 4% closing/registration costs if not supplied
        closing_costs = round(price * 0.04, 2)
        closing_estimated = True
    else:
        closing_costs = float(closing_costs)
        closing_estimated = False

    if financing:
        loan_amount = float(inputs.get("loan_amount") or 0.0)
        if loan_amount == 0 and down_payment is not None:
            loan_amount = max(price - float(down_payment), 0.0)
        elif loan_amount == 0:
            loan_amount = price * 0.80  # standard 80% LTV assumption if financing requested
        actual_down = max(price - loan_amount, 0.0)
        rate = float(loan_rate) if loan_rate is not None else 12.0
        mtg = compute_mortgage_payment(loan_amount, rate, float(loan_term))
        monthly_installment = mtg["monthly_payment"] or 0.0
        total_interest = mtg["total_interest"] or 0.0
        total_repayment = mtg["total_repayment"] or 0.0
        ltv_pct = (loan_amount / price) * 100.0
    else:
        loan_amount = 0.0
        actual_down = price
        monthly_installment = 0.0
        total_interest = 0.0
        total_repayment = 0.0
        ltv_pct = 0.0

    available_liquid = float(max_budget) if max_budget is not None else (
        float(down_payment) if down_payment is not None else None
    )
    remaining_funds = None
    if available_liquid is not None:
        cash_needed_upfront = actual_down + closing_costs
        remaining_funds = round(available_liquid - cash_needed_upfront, 2)

    dti_housing_ratio = None
    monthly_surplus = None
    emergency_reserve_months = None
    stress_risk = "Unknown"

    if income is not None and float(income) > 0:
        inc = float(income)
        dti_housing_ratio = monthly_installment / inc
        monthly_surplus = inc - float(expenses) - monthly_installment
        monthly_burn = max(float(expenses) + monthly_installment, 1.0)
        if remaining_funds is not None:
            emergency_reserve_months = round(remaining_funds / monthly_burn, 1)

        if dti_housing_ratio > 0.45 or (monthly_surplus is not None and monthly_surplus < 0):
            stress_risk = "High"
        elif dti_housing_ratio > 0.30:
            stress_risk = "Moderate"
        else:
            stress_risk = "Low"

    # Build 3 scenarios: Conservative, Moderate, Aggressive
    scenarios = {}
    if income is not None and float(income) > 0:
        inc = float(income)
        for name, max_dti, rate_adj in [
            ("Conservative", 0.28, 2.0),
            ("Moderate", 0.35, 0.0),
            ("Aggressive", 0.45, -1.0),
        ]:
            base_rate = float(loan_rate) if loan_rate is not None else 12.0
            eff_rate = max(base_rate + rate_adj, 0.5)
            max_monthly_pmt = inc * max_dti
            scenarios[name] = {
                "max_dti_pct": int(max_dti * 100),
                "assumed_interest_rate_pct": round(eff_rate, 2),
                "max_recommended_monthly_installment": round(max_monthly_pmt, 2),
                "feasible_at_current_price": monthly_installment <= max_monthly_pmt,
            }

    result.update(
        {
            "calculable": True,
            "purchase_price": round(price, 2),
            "loan_amount": round(loan_amount, 2),
            "down_payment_required": round(actual_down, 2),
            "ltv_pct": round(ltv_pct, 2),
            "monthly_loan_payment": round(monthly_installment, 2),
            "total_interest": round(total_interest, 2),
            "total_repayment": round(total_repayment, 2),
            "estimated_closing_costs": round(closing_costs, 2),
            "closing_costs_estimated": closing_estimated,
            "remaining_funds_after_purchase": remaining_funds,
            "dti_housing_ratio": round(dti_housing_ratio, 4) if dti_housing_ratio is not None else None,
            "monthly_surplus_after_housing": round(monthly_surplus, 2) if monthly_surplus is not None else None,
            "emergency_reserve_months": emergency_reserve_months,
            "financial_stress_risk": stress_risk,
            "scenarios": scenarios,
        }
    )
    return result
