"""Dashboard Pages covering all 13 Real Estate Expert System sections."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from calculations.affordability import assess_affordability
from calculations.financial import analyze_investment
from calculations.valuation import estimate_valuation
from data.database import AssessmentDatabase
from data.unit_conversions import MARLA_STANDARDS, SUPPORTED_UNITS, convert_area
from engine.comparison_engine import compare_properties
from engine.explanation_engine import build_explanation
from engine.property_evaluator import PropertyEvaluator
from engine.recommendation_engine import generate_recommendation
from knowledge_base.loader import get_knowledge_base
from reports.report_generator import ReportGenerator
from .components import (
    render_dynamic_assessment_form,
    render_evaluation_results,
    render_header,
)
from .styles import DASHBOARD_CSS


NAV_SECTIONS = [
    "Home",
    "Start Assessment",
    "Buy",
    "Sell",
    "Rent",
    "Invest",
    "Property Valuation",
    "Property Comparison",
    "Risk Analysis",
    "Financial Calculator",
    "Reports",
    "Knowledge Base",
    "Settings",
]


def _run_and_store(inputs: dict, label: str = "Assessment") -> None:
    evaluator = PropertyEvaluator()
    custom_weights = st.session_state.get("custom_weights")
    ev = evaluator.evaluate(inputs, custom_weights=custom_weights)
    rec = generate_recommendation(ev)
    exp = build_explanation(ev, rec)
    st.session_state["last_evaluation"] = ev
    st.session_state["last_recommendation"] = rec
    st.session_state["last_explanation"] = exp

    db = AssessmentDatabase()
    title = f"{label} — {inputs.get('city') or 'Property'}"
    db.save_assessment(title, ev["inputs"], {"suitability_score": ev["suitability_score"], "recommendation": rec["decision"], "confidence_level": ev["confidence_level"]})


def render_dashboard() -> None:
    st.set_page_config(page_title="Real Estate Expert System", page_icon="🏛️", layout="wide")
    st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)

    with st.sidebar:
        st.title("Navigation")
        page = st.radio("Select Section", NAV_SECTIONS, key="nav_section")
        if st.button("Reset Current Session", use_container_width=True):
            for k in ["last_evaluation", "last_recommendation", "last_explanation"]:
                st.session_state.pop(k, None)
            st.rerun()

    if page == "Home":
        render_header(
            "Real Estate Expert System",
            "Explainable Knowledge-Based Decision Support for Buying, Selling, Renting, Investing & Development",
        )
        c1, c2, c3 = st.columns(3)
        c1.info("**Hybrid Inference Engine**\nForward & backward chaining over transparent JSON rules with conflict resolution.")
        c2.info("**Financial & Valuation**\nGross/Net Yield, NOI vs Cash Flow, 3-scenario Affordability, and multi-approach Valuation.")
        c3.info("**Risk & Jurisdiction Checklists**\n5-dimension risk scoring with Unknown/Unverified safeguards and Pakistan/International legal checklists.")

        db = AssessmentDatabase()
        recent = db.list_assessments(limit=10)
        st.subheader("Recent Saved Assessments")
        if recent:
            st.dataframe(pd.DataFrame(recent), use_container_width=True)
        else:
            st.write("No saved assessments yet. Select **Start Assessment** in the sidebar to begin.")

    elif page in ("Start Assessment", "Buy", "Sell", "Rent", "Invest"):
        goal_map = {
            "Start Assessment": "Buying",
            "Buy": "Buying",
            "Sell": "Selling",
            "Rent": "Renting (Tenant)",
            "Invest": "Investing",
        }
        render_header(f"{page} — Expert Assessment", "Adaptive property evaluation, rule inference, and explainable recommendations.")
        inputs = render_dynamic_assessment_form(default_goal=goal_map[page], key_prefix=page.lower().replace(" ", "_"))
        if st.button("Run Expert Evaluation", type="primary"):
            _run_and_store(inputs, label=page)
        if "last_evaluation" in st.session_state:
            render_evaluation_results(
                st.session_state["last_evaluation"],
                st.session_state["last_recommendation"],
                st.session_state["last_explanation"],
            )

    elif page == "Property Valuation":
        render_header("Property Valuation Engine", "Comparable Sales, Rental Income Capitalization, and Cost Approaches.")
        c1, c2 = st.columns(2)
        asking = c1.number_input("Asking Price", min_value=0.0, value=0.0)
        comps_txt = c2.text_input("Comparable Sale/Listing Prices (comma-separated)", placeholder="e.g. 25000000, 26500000, 24000000")
        c3, c4, c5 = st.columns(3)
        m_rent = c3.number_input("Expected Monthly Rent", min_value=0.0, value=0.0)
        cap_rate = c4.number_input("Market Cap Rate (%)", min_value=1.0, max_value=25.0, value=5.5)
        land_v = c5.number_input("Land Value (Cost Approach)", min_value=0.0, value=0.0)
        if st.button("Estimate Value", type="primary"):
            comp_list = [float(x.strip()) for x in comps_txt.split(",") if x.strip()]
            res = estimate_valuation({"asking_price": asking or None, "comparable_prices": comp_list, "expected_rent": m_rent or None, "market_cap_rate_pct": cap_rate, "land_cost": land_v or None})
            st.json(res)

    elif page == "Property Comparison":
        render_header("Multi-Property Weighted Comparison", "Compare properties across price, yield, cash flow, risk, and suitability.")
        p1_price = st.number_input("Property A Asking Price", min_value=0.0, value=20000000.0)
        p1_rent = st.number_input("Property A Expected Monthly Rent", min_value=0.0, value=90000.0)
        p2_price = st.number_input("Property B Asking Price", min_value=0.0, value=25000000.0)
        p2_rent = st.number_input("Property B Expected Monthly Rent", min_value=0.0, value=140000.0)
        if st.button("Compare Properties", type="primary"):
            props = [
                {"label": "Property A", "goal": "Investing", "country": "Pakistan", "city": "Islamabad", "asking_price": p1_price, "expected_rent": p1_rent, "ownership_verified": True, "area_value": 10, "area_unit": "Marla", "marla_sqft": 250},
                {"label": "Property B", "goal": "Investing", "country": "Pakistan", "city": "Lahore", "asking_price": p2_price, "expected_rent": p2_rent, "ownership_verified": True, "area_value": 10, "area_unit": "Marla", "marla_sqft": 225},
            ]
            cmp_res = compare_properties(props, custom_weights=st.session_state.get("custom_weights"))
            st.info(cmp_res["comparison_note"])
            df_cmp = pd.DataFrame([{k: v for k, v in item.items() if k not in ("evaluation", "missing_critical")} for item in cmp_res["items"]])
            st.dataframe(df_cmp, use_container_width=True)

    elif page == "Risk Analysis":
        render_header("Risk Analysis", "Detailed 5-category risk profile from your most recent assessment.")
        if "last_evaluation" in st.session_state:
            risk = st.session_state["last_evaluation"]["risk"]
            st.metric("Overall Risk", risk["overall_risk"])
            for cat, info in risk["categories"].items():
                st.markdown(f"**{cat} — {info['level']}**: {'; '.join(info['factors'])}")
        else:
            st.info("Run an assessment first to inspect its 5-category risk profile.")

    elif page == "Financial Calculator":
        render_header("Financial & Unit Conversion Calculator", "Quick Investment Yield, Mortgage Affordability & Regional Area Converter.")
        tab_a, tab_b = st.tabs(["Yield & Mortgage", "Regional Area Unit Converter"])
        with tab_a:
            c1, c2, c3 = st.columns(3)
            p = c1.number_input("Purchase Price", min_value=1.0, value=10000000.0)
            r = c2.number_input("Expected Monthly Rent", min_value=0.0, value=50000.0)
            op = c3.number_input("Annual Operating Expenses", min_value=0.0, value=60000.0)
            if st.button("Calculate Investment Metrics"):
                st.json(analyze_investment({"asking_price": p, "expected_rent": r, "annual_operating_expenses": op}))
        with tab_b:
            u1, u2, u3, u4 = st.columns(4)
            val = u1.number_input("Area Value", min_value=0.1, value=10.0)
            from_u = u2.selectbox("From Unit", SUPPORTED_UNITS, index=3)
            to_u = u3.selectbox("To Unit", SUPPORTED_UNITS, index=0)
            m_std = u4.selectbox("Marla Standard", list(MARLA_STANDARDS.keys()))
            converted, err = convert_area(val, from_u, to_u, marla_sqft=MARLA_STANDARDS[m_std])
            if err:
                st.error(err)
            else:
                st.success(f"{val} {from_u} = {converted:,.4f} {to_u}")

    elif page == "Reports":
        render_header("Assessment Reports & Export", "Export your 22-section property assessment report as PDF, CSV, JSON, or Printable HTML.")
        if "last_evaluation" in st.session_state:
            rg = ReportGenerator()
            ev = st.session_state["last_evaluation"]
            rec = st.session_state["last_recommendation"]
            exp = st.session_state["last_explanation"]
            c1, c2, c3, c4 = st.columns(4)
            c1.download_button("Download PDF", rg.to_pdf_bytes(ev, rec, exp), file_name="property_assessment_report.pdf", mime="application/pdf")
            c2.download_button("Download CSV", rg.to_csv_bytes(ev, rec, exp), file_name="property_assessment_report.csv", mime="text/csv")
            c3.download_button("Download JSON", rg.to_json_bytes(ev, rec, exp), file_name="property_assessment_report.json", mime="application/json")
            c4.download_button("Download Printable HTML", rg.to_html_bytes(ev, rec, exp), file_name="property_assessment_report.html", mime="text/html")
        else:
            st.info("Run an assessment first to generate downloadable reports.")

    elif page == "Knowledge Base":
        render_header("Expert Knowledge Base", "Inspect all separated JSON decision rules and scoring criteria.")
        kb = get_knowledge_base()
        rules = kb.get_rules()
        st.caption(f"Knowledge Base Version: {kb.rules_version} | Total Rules: {len(rules)}")
        df_rules = pd.DataFrame([{"rule_id": r["rule_id"], "category": r["category"], "name": r["name"], "severity": r["severity"], "explanation": r["explanation"]} for r in rules])
        st.dataframe(df_rules, use_container_width=True)

    elif page == "Settings":
        render_header("Scoring Weights & System Settings", "Customize 0–100 Suitability Score category weights.")
        w_fin = st.slider("Financial Weight", 0.0, 1.0, 0.25, 0.05)
        w_loc = st.slider("Location Weight", 0.0, 1.0, 0.20, 0.05)
        w_cond = st.slider("Condition Weight", 0.0, 1.0, 0.15, 0.05)
        w_leg = st.slider("Legal Weight", 0.0, 1.0, 0.15, 0.05)
        w_req = st.slider("Requirement Match Weight", 0.0, 1.0, 0.15, 0.05)
        w_inv = st.slider("Investment Weight", 0.0, 1.0, 0.10, 0.05)
        total_w = round(w_fin + w_loc + w_cond + w_leg + w_req + w_inv, 2)
        st.write(f"Total Weight Sum: **{total_w}** (normalized automatically during scoring)")
        if st.button("Save Custom Weights"):
            st.session_state["custom_weights"] = {
                "financial": w_fin, "location": w_loc, "condition": w_cond,
                "legal": w_leg, "requirement_match": w_req, "investment": w_inv,
            }
            st.success("Custom scoring weights saved for this session.")
