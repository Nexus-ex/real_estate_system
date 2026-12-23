"""Reusable Streamlit UI components and Plotly visualizations."""

from __future__ import annotations

from typing import Any, Dict, List

import plotly.graph_objects as go
import streamlit as st

from data.unit_conversions import MARLA_STANDARDS, SUPPORTED_UNITS
from knowledge_base.loader import get_knowledge_base


def render_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="re-header"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def render_dynamic_assessment_form(default_goal: str = "Buying", key_prefix: str = "main") -> Dict[str, Any]:
    """Render an adaptive, goal-aware property intake form with tooltips and unit selection."""
    kb = get_knowledge_base()
    taxonomy = kb.get_taxonomy()
    categories = kb.get_property_categories()

    with st.expander("1. User Profile & Objective", expanded=True):
        c1, c2, c3 = st.columns(3)
        goal_options = kb.get_user_goals()
        goal_idx = goal_options.index(default_goal) if default_goal in goal_options else 0
        goal = c1.selectbox("Primary Goal", goal_options, index=goal_idx, key=f"{key_prefix}_goal")
        currency = c2.selectbox("Preferred Currency", taxonomy.get("currencies", ["PKR", "USD"]), key=f"{key_prefix}_curr")
        exp_level = c3.selectbox(
            "Experience Level",
            ["First-time", "Intermediate", "Experienced Investor", "Developer / Professional"],
            key=f"{key_prefix}_exp",
        )

    with st.expander("2. Property Classification & Location", expanded=True):
        c1, c2, c3 = st.columns(3)
        cat_list = list(categories.keys())
        prop_cat = c1.selectbox("Property Category", cat_list, key=f"{key_prefix}_cat")
        subtypes = categories.get(prop_cat, ["Custom Property Type"])
        prop_sub = c2.selectbox("Property Subtype", subtypes, key=f"{key_prefix}_sub")
        loc_type = c3.selectbox("Location Type", taxonomy.get("location_types", ["Urban"]), key=f"{key_prefix}_loctype")

        l1, l2, l3 = st.columns(3)
        country = l1.text_input("Country", value="Pakistan", key=f"{key_prefix}_country", help="Used for jurisdiction-aware legal checklists.")
        city = l2.text_input("City / District", value="", key=f"{key_prefix}_city")
        locality = l3.text_input("Neighborhood / Sector / Locality", value="", key=f"{key_prefix}_locality")

        l4, l5 = st.columns(2)
        infra_opt = l4.selectbox("Area Infrastructure Status", ["Unknown", "Complete", "Incomplete"], key=f"{key_prefix}_infra")
        hazard_opt = l5.selectbox("Flood / Seismic / Hazard Zone?", ["Unknown", "No", "Yes"], key=f"{key_prefix}_hazard")

    with st.expander("3. Property Specifications & Condition", expanded=True):
        s1, s2, s3 = st.columns(3)
        area_val = s1.number_input("Total / Plot Area", min_value=0.0, value=0.0, step=0.5, key=f"{key_prefix}_area")
        area_unit = s2.selectbox("Area Unit", [""] + SUPPORTED_UNITS, key=f"{key_prefix}_unit")
        marla_std_label = s3.selectbox(
            "Regional Marla Standard (if Marla/Kanal)",
            ["Not Specified"] + list(MARLA_STANDARDS.keys()),
            key=f"{key_prefix}_marla",
            help="Marla size varies by region (272.25, 250, or 225 sq ft).",
        )
        marla_sqft = MARLA_STANDARDS.get(marla_std_label)

        s4, s5, s6 = st.columns(3)
        bedrooms = s4.number_input("Bedrooms", min_value=0, value=0, step=1, key=f"{key_prefix}_beds")
        bathrooms = s5.number_input("Bathrooms", min_value=0, value=0, step=1, key=f"{key_prefix}_baths")
        prop_age = s6.number_input("Property Age (years)", min_value=0, value=0, step=1, key=f"{key_prefix}_age")

        s7, s8, s9 = st.columns(3)
        cond = s7.selectbox("Building Condition", ["Unknown", "Excellent", "Good", "Fair", "Poor", "Needs Major Repair"], key=f"{key_prefix}_cond")
        struct_cracks = s8.checkbox("Structural Cracks / Foundation Issues", key=f"{key_prefix}_cracks")
        dampness = s9.checkbox("Severe Dampness / Water Leakage", key=f"{key_prefix}_damp")

    with st.expander("4. Legal & Documentation Status", expanded=True):
        d1, d2, d3 = st.columns(3)
        own_type = d1.selectbox("Ownership Type", taxonomy.get("ownership_types", ["Unknown"]), key=f"{key_prefix}_owntype")
        own_ver_opt = d2.selectbox("Ownership Documents Verified?", ["Unknown", "Yes", "No"], key=f"{key_prefix}_ownver")
        lit_flag = d3.checkbox("Pending Litigation / Lien / Encumbrance", key=f"{key_prefix}_lit")
        d4, d5 = st.columns(2)
        unauth_const = d4.checkbox("Unauthorized Construction", key=f"{key_prefix}_unauth")
        zoning_ok = d5.selectbox("Zoning Compliant?", ["Unknown", "Yes", "No"], key=f"{key_prefix}_zoning")

    with st.expander("5. Financial & Goal-Specific Inputs", expanded=True):
        f1, f2, f3 = st.columns(3)
        asking_price = None
        max_budget = None
        monthly_rent = None
        max_rent_budget = None
        expected_rent = None

        if goal in ("Buying", "Investing", "Selling", "Property Comparison", "General Consultation"):
            asking_price = f1.number_input(f"Asking / Purchase Price ({currency})", min_value=0.0, value=0.0, step=100000.0, key=f"{key_prefix}_price")
        if goal in ("Buying", "Investing"):
            max_budget = f2.number_input(f"Maximum Budget ({currency})", min_value=0.0, value=0.0, step=100000.0, key=f"{key_prefix}_budget")
        if goal == "Selling":
            selling_urgency = f2.selectbox("Selling Urgency", ["Low", "Moderate", "High"], key=f"{key_prefix}_urgency")
        else:
            selling_urgency = None

        if goal in ("Renting (Tenant)",):
            monthly_rent = f1.number_input(f"Monthly Rent ({currency})", min_value=0.0, value=0.0, step=5000.0, key=f"{key_prefix}_mrent")
            max_rent_budget = f2.number_input(f"Max Monthly Rent Budget ({currency})", min_value=0.0, value=0.0, step=5000.0, key=f"{key_prefix}_mbudget")
            lease_clear = f3.selectbox("Lease & Maintenance Terms Clear?", ["Unknown", "Yes", "No"], key=f"{key_prefix}_leaseclr")
        else:
            lease_clear = "Unknown"

        if goal in ("Investing", "Leasing (Landlord)", "Selling"):
            expected_rent = f3.number_input(f"Expected Monthly Rent ({currency})", min_value=0.0, value=0.0, step=5000.0, key=f"{key_prefix}_exprent")

        # Financing & Income
        fin_req = st.checkbox("Financing / Mortgage Required?", key=f"{key_prefix}_finreq")
        loan_amount, loan_rate, loan_term, down_pmt = 0.0, 12.0, 20.0, 0.0
        if fin_req:
            fc1, fc2, fc3, fc4 = st.columns(4)
            down_pmt = fc1.number_input(f"Down Payment ({currency})", min_value=0.0, value=0.0, key=f"{key_prefix}_down")
            loan_amount = fc2.number_input(f"Loan Amount ({currency})", min_value=0.0, value=0.0, key=f"{key_prefix}_loan")
            loan_rate = fc3.number_input("Interest Rate (%)", min_value=0.0, max_value=60.0, value=12.0, key=f"{key_prefix}_rate")
            loan_term = fc4.number_input("Loan Term (Years)", min_value=1.0, max_value=50.0, value=20.0, key=f"{key_prefix}_term")

        ic1, ic2, ic3 = st.columns(3)
        monthly_income = ic1.number_input(f"Monthly Income ({currency}, optional)", min_value=0.0, value=0.0, key=f"{key_prefix}_inc")
        monthly_expenses = ic2.number_input(f"Monthly Expenses ({currency}, optional)", min_value=0.0, value=0.0, key=f"{key_prefix}_expns")
        annual_opex = ic3.number_input(f"Annual Property OpEx ({currency}, optional)", min_value=0.0, value=0.0, key=f"{key_prefix}_opex")

        # Investment / Construction extras
        inv_focus, target_yield, vacancy_pct, app_pct, horizon_yrs = "Balanced", 5.0, 5.0, None, 5
        if goal == "Investing":
            iv1, iv2, iv3, iv4 = st.columns(4)
            inv_focus = iv1.selectbox("Investment Focus", ["Rental Income", "Capital Appreciation", "Balanced"], key=f"{key_prefix}_invfoc")
            target_yield = iv2.number_input("Target Net Yield (%)", min_value=0.0, max_value=50.0, value=5.0, key=f"{key_prefix}_tyield")
            vacancy_pct = iv3.number_input("Vacancy Rate (%)", min_value=0.0, max_value=100.0, value=5.0, key=f"{key_prefix}_vac")
            horizon_yrs = iv4.number_input("Horizon (Years)", min_value=1, max_value=30, value=5, key=f"{key_prefix}_hor")

        land_cost, const_cost, permits_ok, cont_pct = 0.0, 0.0, None, 10.0
        if goal in ("Building / Construction", "Developing"):
            cc1, cc2, cc3, cc4 = st.columns(4)
            land_cost = cc1.number_input(f"Land Cost ({currency})", min_value=0.0, value=0.0, key=f"{key_prefix}_lcost")
            const_cost = cc2.number_input(f"Construction Cost ({currency})", min_value=0.0, value=0.0, key=f"{key_prefix}_ccost")
            cont_pct = cc3.number_input("Contingency (%)", min_value=0.0, max_value=100.0, value=10.0, key=f"{key_prefix}_cont")
            permits_ok = cc4.selectbox("Permits Approved?", ["Unknown", "Yes", "No"], key=f"{key_prefix}_permits")

        market_est = st.number_input(f"Comparable Market Estimate ({currency}, optional)", min_value=0.0, value=0.0, key=f"{key_prefix}_mest")

    def _tri(val: str) -> Any:
        if val in ("Yes", "Complete"):
            return True
        if val in ("No", "Incomplete"):
            return False
        return None

    return {
        "goal": goal,
        "currency": currency,
        "experience_level": exp_level,
        "property_category": prop_cat,
        "property_subtype": prop_sub,
        "location_type": loc_type,
        "country": country or None,
        "city": city or None,
        "locality": locality or None,
        "infrastructure_complete": _tri(infra_opt),
        "flood_or_hazard_zone": _tri(hazard_opt),
        "area_value": area_val if area_val > 0 else None,
        "area_unit": area_unit or None,
        "marla_sqft": marla_sqft,
        "bedrooms": bedrooms if bedrooms > 0 else None,
        "bathrooms": bathrooms if bathrooms > 0 else None,
        "property_age": prop_age if prop_age > 0 else None,
        "building_condition": None if cond == "Unknown" else cond,
        "structural_cracks_or_foundation": struct_cracks,
        "severe_dampness_or_leakage": dampness,
        "ownership_type": own_type,
        "ownership_verified": _tri(own_ver_opt),
        "pending_litigation": lit_flag,
        "unauthorized_construction": unauth_const,
        "zoning_compliant": _tri(zoning_ok),
        "asking_price": asking_price if asking_price and asking_price > 0 else None,
        "max_budget": max_budget if max_budget and max_budget > 0 else None,
        "selling_urgency": selling_urgency,
        "monthly_rent": monthly_rent if monthly_rent and monthly_rent > 0 else None,
        "max_monthly_rent_budget": max_rent_budget if max_rent_budget and max_rent_budget > 0 else None,
        "lease_terms_clear": _tri(lease_clear),
        "expected_rent": expected_rent if expected_rent and expected_rent > 0 else None,
        "financing_required": fin_req,
        "available_down_payment": down_pmt if down_pmt > 0 else None,
        "loan_amount": loan_amount if loan_amount > 0 else None,
        "loan_interest_rate": loan_rate if fin_req else None,
        "loan_term_years": loan_term if fin_req else None,
        "monthly_income": monthly_income if monthly_income > 0 else None,
        "monthly_expenses": monthly_expenses if monthly_expenses > 0 else None,
        "annual_operating_expenses": annual_opex if annual_opex > 0 else None,
        "investment_focus": inv_focus,
        "target_net_yield": target_yield,
        "vacancy_rate_pct": vacancy_pct,
        "investment_horizon_years": horizon_yrs,
        "expected_appreciation_pct": app_pct,
        "land_cost": land_cost if land_cost > 0 else None,
        "construction_cost": const_cost if const_cost > 0 else None,
        "contingency_pct": cont_pct if goal in ("Building / Construction", "Developing") else None,
        "permits_approved": _tri(permits_ok) if permits_ok else None,
        "market_estimate": market_est if market_est > 0 else None,
    }


def render_score_and_risk_charts(evaluation: Dict[str, Any]) -> None:
    """Render Plotly Suitability Score Breakdown and Risk Assessment charts."""
    col1, col2 = st.columns(2)

    with col1:
        cats = []
        vals = []
        for k, v in evaluation["category_scores"].items():
            if v is not None:
                cats.append(k.replace("_", " ").title())
                vals.append(v)
        if cats:
            fig = go.Figure(
                go.Bar(
                    x=vals,
                    y=cats,
                    orientation="h",
                    marker_color="#0F766E",
                    text=[f"{v:.0f}" for v in vals],
                    textposition="auto",
                )
            )
            fig.update_layout(
                title="Category Score Breakdown (0–100)",
                xaxis_range=[0, 100],
                height=320,
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Insufficient scored categories to plot breakdown.")

    with col2:
        risk_map = {"Low": 1, "Moderate": 2, "High": 3, "Critical": 4, "Unknown / Unverified": 2.5}
        color_map = {"Low": "#16A34A", "Moderate": "#D97706", "High": "#EA580C", "Critical": "#DC2626", "Unknown / Unverified": "#64748B"}
        r_cats = list(evaluation["risk"]["categories"].keys())
        r_levels = [evaluation["risk"]["categories"][c]["level"] for c in r_cats]
        fig_r = go.Figure(
            go.Bar(
                x=[risk_map.get(lvl, 0) for lvl in r_levels],
                y=r_cats,
                orientation="h",
                marker_color=[color_map.get(lvl, "#64748B") for lvl in r_levels],
                text=r_levels,
                textposition="auto",
            )
        )
        fig_r.update_layout(
            title="5-Dimension Risk Profile",
            xaxis=dict(tickvals=[1, 2, 3, 4], ticktext=["Low", "Moderate", "High", "Critical"], range=[0, 4.5]),
            height=320,
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig_r, use_container_width=True)


def render_evaluation_results(
    evaluation: Dict[str, Any],
    recommendation: Dict[str, Any],
    explanation: Dict[str, Any],
) -> None:
    """Display complete explainable results: KPIs, validation alerts, rules, risks, and legal checklist."""
    val = evaluation["validation"]

    for err in val.errors:
        st.error(f"Validation Error: {err}")
    for con in val.contradictions:
        st.error(f"Contradiction Detected: {con}")
    for amb in val.ambiguities:
        st.warning(f"Clarification Needed: {amb}")
    for ext in val.extreme_flags:
        st.warning(f"Sanity Check: {ext}")

    # Progress & Top KPIs
    st.progress(min(int(evaluation["data_completeness_pct"]), 100), text=f"Data Completeness: {evaluation['data_completeness_pct']}%")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Recommendation", recommendation["decision"])
    score_txt = f"{evaluation['suitability_score']}/100" if evaluation["suitability_score"] is not None else "Preliminary N/A"
    k2.metric("Suitability Score", score_txt)
    k3.metric("Overall Risk", evaluation["risk"]["overall_risk"])
    k4.metric("Confidence Level", evaluation["confidence_level"])

    st.info(explanation["why_summary"])

    render_score_and_risk_charts(evaluation)

    tabs = st.tabs(["Rules & Explanation", "Financial & Valuation", "Risk & Legal Checklist", "Adaptive Follow-Up Questions"])

    with tabs[0]:
        st.subheader("Fired Expert Rules")
        if explanation["fired_rules_detail"]:
            for r in explanation["fired_rules_detail"]:
                st.markdown(f"**[{r['rule_id']}] {r['name']}** (`{r['severity'].upper()}`) — {r['explanation']}")
                st.caption(f"Recommended Action: {r['recommendation']}")
        else:
            st.write("No warning or trigger rules fired for the supplied inputs.")

        if explanation["conflicts_detected"]:
            st.warning(" | ".join(explanation["conflicts_detected"]))

        st.subheader("Recommended Next Steps")
        for step in recommendation["next_actions"]:
            st.markdown(f"- {step}")

        if recommendation["alternatives"]:
            st.subheader("Alternative Options")
            for alt in recommendation["alternatives"]:
                st.markdown(f"- {alt}")

    with tabs[1]:
        fin = evaluation["financial"]
        aff = evaluation["affordability"]
        val_est = evaluation["valuation"]
        if fin.get("calculable"):
            fc1, fc2, fc3, fc4 = st.columns(4)
            fc1.metric("Gross Yield", f"{fin['gross_rental_yield']}%")
            fc2.metric("Net Yield", f"{fin['net_rental_yield']}%")
            fc3.metric("Annual NOI", f"{fin['noi']:,.0f}")
            fc4.metric("Annual Cash Flow", f"{fin['annual_cash_flow']:,.0f}")
            st.caption(f"Cash-on-Cash Return: {fin['cash_on_cash_return']}% | Break-Even Monthly Rent: {fin['break_even_monthly_rent']:,.0f}")
        else:
            st.write("Investment yield metrics not calculated (missing price or expected rent).")

        if aff.get("calculable"):
            st.subheader("Affordability & Financing")
            st.json({k: v for k, v in aff.items() if k != "disclaimer"})
            st.caption(aff["disclaimer"])

        st.subheader("Valuation Estimate")
        st.write(f"**Status:** {val_est['valuation_status']}")
        if val_est.get("estimated_value_midpoint"):
            st.write(f"Preliminary Range: {val_est['preliminary_range_low']:,.0f} – {val_est['preliminary_range_high']:,.0f}")
        st.caption(val_est["disclaimer"])

    with tabs[2]:
        st.subheader("Risk Breakdown")
        for cat, info in evaluation["risk"]["categories"].items():
            st.markdown(f"**{cat} Risk — {info['level']}**: {'; '.join(info['factors'])}")

        st.subheader(f"Legal Documentation Checklist ({evaluation['legal_checklist']['country']})")
        st.caption(evaluation["legal_checklist"]["message"])
        for doc in evaluation["legal_checklist"]["documents"]:
            st.markdown(f"- **{doc['document']}** ({doc['criticality']}): {doc['purpose']}")
        st.warning(evaluation["legal_checklist"]["disclaimer"])

    with tabs[3]:
        qs = evaluation["adaptive_questions"]
        if qs:
            st.write("Answering these dynamically selected questions will improve confidence:")
            for q in qs:
                req_tag = "Required" if q["required"] else "Optional"
                st.markdown(f"- **[{req_tag}] {q['question']}** — _{q['reason']}_")
        else:
            st.success("All key adaptive questions for this goal have been answered.")
