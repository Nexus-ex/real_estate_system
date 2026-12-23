"""Investment & Rental Financial Analysis Engine."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def compute_mortgage_payment(
    principal: float,
    annual_interest_rate_pct: float,
    loan_term_years: float,
) -> Dict[str, Optional[float]]:
    """Compute monthly mortgage payment (PMT), total interest, and total repayment."""
    if principal <= 0 or loan_term_years <= 0:
        return {
            "monthly_payment": 0.0,
            "annual_debt_service": 0.0,
            "total_repayment": 0.0,
            "total_interest": 0.0,
        }
    n_months = int(round(loan_term_years * 12))
    r_monthly = (annual_interest_rate_pct / 100.0) / 12.0
    if r_monthly == 0:
        pmt = principal / n_months
    else:
        pmt = principal * (r_monthly * (1 + r_monthly) ** n_months) / ((1 + r_monthly) ** n_months - 1)
    total_repay = pmt * n_months
    total_interest = total_repay - principal
    return {
        "monthly_payment": round(pmt, 2),
        "annual_debt_service": round(pmt * 12.0, 2),
        "total_repayment": round(total_repay, 2),
        "total_interest": round(total_interest, 2),
    }


def analyze_investment(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute Gross Yield, Net Yield, NOI (explicitly separated from Cash Flow),
    Cash Flow, Cash-on-Cash Return, ROI over holding period, Break-Even Rent/Occupancy,
    and Appreciation Projection (only when assumptions are supplied).
    """
    purchase_price = inputs.get("asking_price") or inputs.get("expected_purchase_price")
    monthly_rent = inputs.get("expected_rent") or inputs.get("monthly_rent")
    closing_costs = inputs.get("transaction_costs") or 0.0
    renovation_cost = inputs.get("renovation_cost") or 0.0

    result: Dict[str, Any] = {
        "calculable": False,
        "missing_inputs": [],
        "assumptions": [],
        "included_in_noi": [],
        "excluded_from_noi": ["Mortgage/Financing debt service", "Income taxes", "Depreciation"],
    }

    if not purchase_price or purchase_price <= 0:
        result["missing_inputs"].append("Purchase / asking price")
        return result

    total_property_investment = float(purchase_price) + float(closing_costs) + float(renovation_cost)

    if monthly_rent is None:
        result["missing_inputs"].append("Expected monthly rent")
        return result

    annual_gross_rent = float(monthly_rent) * 12.0
    vacancy_pct = inputs.get("vacancy_rate_pct")
    if vacancy_pct is None:
        vacancy_pct = 5.0
        result["assumptions"].append("Vacancy rate assumed at 5.0% (not provided by user).")
    else:
        vacancy_pct = float(vacancy_pct)

    vacancy_loss = annual_gross_rent * (vacancy_pct / 100.0)
    effective_gross_income = annual_gross_rent - vacancy_loss

    # Operating expenses breakdown
    op_exp_items = {
        "property_taxes": float(inputs.get("property_taxes") or 0.0),
        "maintenance_expenses": float(inputs.get("maintenance_expenses") or 0.0),
        "insurance": float(inputs.get("insurance") or 0.0),
        "management_costs": float(inputs.get("management_costs") or 0.0),
        "utility_expenses": float(inputs.get("utility_expenses") or 0.0),
    }
    explicit_annual_opex = inputs.get("annual_operating_expenses")
    if explicit_annual_opex is not None and sum(op_exp_items.values()) == 0:
        total_opex = float(explicit_annual_opex)
        result["included_in_noi"] = ["Declared annual operating expenses", f"Vacancy loss ({vacancy_pct:.1f}%)"]
    else:
        total_opex = sum(op_exp_items.values())
        included = [k.replace("_", " ").title() for k, v in op_exp_items.items() if v > 0]
        included.append(f"Vacancy loss ({vacancy_pct:.1f}%)")
        if total_opex == 0:
            result["assumptions"].append(
                "No recurring operating expenses (tax, maintenance, insurance, management) were provided; NOI assumes 0 non-vacancy opex."
            )
        result["included_in_noi"] = included

    noi = effective_gross_income - total_opex
    gross_yield = (annual_gross_rent / float(purchase_price)) * 100.0
    net_yield = (noi / total_property_investment) * 100.0 if total_property_investment > 0 else 0.0

    # Financing & Cash Flow
    loan_amount = float(inputs.get("loan_amount") or 0.0)
    annual_debt_service = 0.0
    if inputs.get("financing_required") and loan_amount > 0:
        rate = float(inputs.get("loan_interest_rate") or 0.0)
        term = float(inputs.get("loan_term_years") or 20.0)
        if inputs.get("loan_interest_rate") is None:
            result["assumptions"].append("Loan interest rate not provided; debt service assumes 0% rate.")
        mtg = compute_mortgage_payment(loan_amount, rate, term)
        annual_debt_service = mtg["annual_debt_service"] or 0.0

    annual_cash_flow = noi - annual_debt_service
    monthly_cash_flow = annual_cash_flow / 12.0

    down_payment = inputs.get("available_down_payment")
    if loan_amount > 0:
        cash_invested = max(float(purchase_price) - loan_amount, 0.0) + float(closing_costs) + float(renovation_cost)
    elif down_payment is not None and float(down_payment) > 0:
        cash_invested = float(down_payment) + float(closing_costs) + float(renovation_cost)
    else:
        cash_invested = total_property_investment

    cash_on_cash = (annual_cash_flow / cash_invested) * 100.0 if cash_invested > 0 else 0.0

    # Break-even analysis
    total_annual_costs = total_opex + annual_debt_service
    break_even_monthly_rent = total_annual_costs / 12.0
    break_even_occupancy_pct = (
        (total_annual_costs / annual_gross_rent) * 100.0 if annual_gross_rent > 0 else None
    )

    # Multi-year ROI (explicit horizon)
    horizon_years = int(inputs.get("investment_horizon_years") or 5)
    appreciation_pct = inputs.get("expected_appreciation_pct")
    projected_future_value = None
    total_roi_pct = None
    if appreciation_pct is not None:
        projected_future_value = float(purchase_price) * ((1.0 + float(appreciation_pct) / 100.0) ** horizon_years)
        capital_gain = projected_future_value - float(purchase_price)
        cumulative_cf = annual_cash_flow * horizon_years
        if cash_invested > 0:
            total_roi_pct = ((cumulative_cf + capital_gain) / cash_invested) * 100.0
        result["assumptions"].append(
            f"Appreciation projection ({appreciation_pct}%/yr over {horizon_years} yrs) is an unguaranteed estimate based on user-supplied assumptions."
        )
    else:
        # Cash-flow-only ROI over horizon
        if cash_invested > 0:
            total_roi_pct = ((annual_cash_flow * horizon_years) / cash_invested) * 100.0
        result["assumptions"].append(
            f"ROI over {horizon_years} years reflects cumulative pre-tax cash flow only (no appreciation assumption supplied)."
        )

    result.update(
        {
            "calculable": True,
            "purchase_price": round(float(purchase_price), 2),
            "total_property_investment": round(total_property_investment, 2),
            "cash_invested": round(cash_invested, 2),
            "annual_gross_rent": round(annual_gross_rent, 2),
            "vacancy_loss": round(vacancy_loss, 2),
            "effective_gross_income": round(effective_gross_income, 2),
            "annual_operating_expenses": round(total_opex, 2),
            "noi": round(noi, 2),
            "annual_debt_service": round(annual_debt_service, 2),
            "annual_cash_flow": round(annual_cash_flow, 2),
            "monthly_cash_flow": round(monthly_cash_flow, 2),
            "gross_rental_yield": round(gross_yield, 2),
            "net_rental_yield": round(net_yield, 2),
            "cash_on_cash_return": round(cash_on_cash, 2),
            "break_even_monthly_rent": round(break_even_monthly_rent, 2),
            "break_even_occupancy_pct": round(break_even_occupancy_pct, 2) if break_even_occupancy_pct is not None else None,
            "horizon_years": horizon_years,
            "projected_future_value": round(projected_future_value, 2) if projected_future_value is not None else None,
            "total_roi_pct": round(total_roi_pct, 2) if total_roi_pct is not None else None,
        }
    )
    return result
