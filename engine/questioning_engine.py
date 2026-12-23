"""Smart Adaptive Questioning Engine driven by user goal, property type, and backward chaining."""

from __future__ import annotations

from typing import Any, Dict, List


def get_adaptive_questions(inputs: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Dynamically return relevant follow-up questions based on goal, property category,
    financing choice, regional area units, and missing critical facts.
    """
    goal = inputs.get("goal", "Buying")
    category = inputs.get("property_category", "Residential")
    questions: List[Dict[str, Any]] = []

    def add_q(key: str, prompt: str, reason: str, required: bool = False) -> None:
        val = inputs.get(key)
        if val is None or val == "":
            questions.append(
                {
                    "field": key,
                    "question": prompt,
                    "reason": reason,
                    "required": required,
                }
            )

    # Core location & jurisdiction
    add_q("country", "Which country is the property located in?", "Required for jurisdiction-specific legal checklists.", True)
    add_q("city", "Which city/district and locality is the property in?", "Required for location and market context.", True)

    # Area unit clarification
    if inputs.get("area_value") is not None and not inputs.get("area_unit"):
        questions.append(
            {
                "field": "area_unit",
                "question": "Which unit applies to the entered area (sq ft, sq m, sq yd, Marla, Kanal, Acres)?",
                "reason": "Prevents unit-conversion errors.",
                "required": True,
            }
        )
    if inputs.get("area_unit") in ("Marla", "Kanal") and not inputs.get("marla_sqft"):
        questions.append(
            {
                "field": "marla_sqft",
                "question": "Which regional Marla standard applies (272.25, 250, or 225 sq ft per Marla)?",
                "reason": "Marla and Kanal sizes vary by city and housing authority.",
                "required": True,
            }
        )

    # Goal-specific adaptive questions
    if goal in ("Buying", "Investing"):
        add_q("asking_price", "What is the asking or expected purchase price?", "Needed for budget, yield, and valuation analysis.", True)
        add_q("max_budget", "What is your maximum total budget?", "Needed to evaluate financial suitability.", True)
        add_q("ownership_verified", "Have ownership/title documents been officially verified?", "Critical to avoid unresolved legal risk.", True)
        if inputs.get("financing_required"):
            add_q("loan_interest_rate", "What annual loan interest rate (%) is expected?", "Needed for mortgage installment and affordability.", True)
            add_q("loan_term_years", "What is the loan term (years)?", "Needed for monthly payment calculation.", True)

    if goal == "Investing":
        add_q("investment_focus", "Is your primary investment goal Rental Income, Capital Appreciation, or Balanced?", "Shapes yield vs appreciation rules.", True)
        add_q("expected_rent", "What is the expected monthly rental income?", "Needed for Gross/Net Yield, NOI, and Cash Flow.", True)
        add_q("investment_horizon_years", "What is your planned holding period (years)?", "Needed for multi-year ROI calculation.", False)

    if goal == "Selling":
        add_q("asking_price", "What listing/asking price are you considering?", "Needed to compare against market estimates.", True)
        add_q("selling_urgency", "How urgent is the sale (Low, Moderate, High)?", "Determines hold/improve vs quick-sale strategy.", True)
        add_q("ownership_verified", "Are all title, tax, and NOC documents ready for transfer?", "Needed for transaction readiness.", True)

    if goal == "Renting (Tenant)":
        add_q("monthly_rent", "What is the monthly rent?", "Needed for rental budget and income-burden checks.", True)
        add_q("max_monthly_rent_budget", "What is your maximum monthly rental budget?", "Needed to assess affordability.", True)
        add_q("lease_terms_clear", "Are maintenance responsibilities, deposit refund rules, and rent escalation clearly written in the lease?", "Prevents tenant-landlord disputes.", False)

    if goal == "Leasing (Landlord)":
        add_q("expected_rent", "What monthly rent do you expect to charge?", "Needed for yield and cash-flow analysis.", True)
        add_q("vacancy_rate_pct", "What annual vacancy rate (%) do you expect?", "Needed for realistic effective gross income.", False)

    if goal in ("Building / Construction", "Developing"):
        add_q("land_cost", "What is the land acquisition cost (or current land value)?", "Needed for total development cost.", True)
        add_q("construction_cost", "What is the estimated construction cost?", "Needed for feasibility and contingency.", True)
        add_q("permits_approved", "Are building plans and development permits approved?", "Critical regulatory gate before construction.", True)
        add_q("contingency_pct", "What construction contingency percentage (%) is budgeted?", "Standard buffer is 10–15%.", False)

    # Category-specific questions (only for built residential/commercial)
    if category in ("Residential", "Commercial") and "Plot" not in str(inputs.get("property_subtype", "")) and "Land" not in str(inputs.get("property_subtype", "")):
        add_q("building_condition", "What is the physical condition of the building (Excellent, Good, Fair, Poor)?", "Needed for structural risk and repair uncertainty.", False)

    return questions
