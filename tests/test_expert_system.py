"""Comprehensive automated test suite for the Real Estate Expert System."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from calculations.affordability import assess_affordability
from calculations.construction import assess_construction_feasibility
from calculations.financial import analyze_investment
from calculations.valuation import estimate_valuation
from data.database import AssessmentDatabase
from data.legal_checklists import get_legal_checklist
from data.unit_conversions import convert_area, needs_marla_standard_clarification
from engine.comparison_engine import compare_properties
from engine.explanation_engine import build_explanation
from engine.property_evaluator import PropertyEvaluator
from engine.recommendation_engine import generate_recommendation
from reports.report_generator import ReportGenerator
from validators.input_validator import InputValidator


class TestRealEstateExpertSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.evaluator = PropertyEvaluator()
        self.validator = InputValidator()

    def _base_buying(self) -> dict:
        return {
            "goal": "Buying",
            "currency": "PKR",
            "country": "Pakistan",
            "city": "Islamabad",
            "property_category": "Residential",
            "property_subtype": "House",
            "area_value": 10,
            "area_unit": "Marla",
            "marla_sqft": 250.0,
            "asking_price": 30000000,
            "max_budget": 35000000,
            "financing_required": False,
            "ownership_verified": True,
            "building_condition": "Good",
            "infrastructure_complete": True,
            "flood_or_hazard_zone": False,
            "comparable_prices": [29500000, 31000000, 30500000],
        }

    # 1-4: Buying scenarios
    def test_basic_buying_assessment_within_budget(self) -> None:
        ev = self.evaluator.evaluate(self._base_buying())
        rec = generate_recommendation(ev)
        self.assertIsNotNone(ev["suitability_score"])
        self.assertGreaterEqual(ev["suitability_score"], 65.0)
        self.assertIn(rec["decision"], ("Suitable", "Strongly Suitable"))

    def test_buying_above_budget(self) -> None:
        data = self._base_buying()
        data["asking_price"] = 45000000
        data["max_budget"] = 30000000
        data["financing_required"] = False
        ev = self.evaluator.evaluate(data)
        rec = generate_recommendation(ev)
        fired_ids = {r["rule_id"] for r in ev["inference"].fired_rules}
        self.assertIn("BUY-001", fired_ids)
        self.assertEqual(rec["decision"], "Not Recommended")
        self.assertTrue(len(rec["alternatives"]) > 0)

    def test_buying_insufficient_funds_for_transaction_costs(self) -> None:
        data = self._base_buying()
        data["asking_price"] = 30000000
        data["max_budget"] = 30500000
        data["transaction_costs"] = 1500000
        ev = self.evaluator.evaluate(data)
        fired_ids = {r["rule_id"] for r in ev["inference"].fired_rules}
        self.assertIn("BUY-002", fired_ids)

    # 5-7: Investment cash flow & yield
    def test_investment_positive_cash_flow_and_roi(self) -> None:
        fin = analyze_investment(
            {
                "asking_price": 10000000,
                "expected_rent": 80000,
                "vacancy_rate_pct": 5.0,
                "annual_operating_expenses": 120000,
                "investment_horizon_years": 5,
                "expected_appreciation_pct": 6.0,
            }
        )
        self.assertTrue(fin["calculable"])
        self.assertGreater(fin["annual_cash_flow"], 0)
        self.assertAlmostEqual(fin["gross_rental_yield"], 9.6, places=1)
        self.assertGreater(fin["net_rental_yield"], 7.0)
        self.assertGreater(fin["total_roi_pct"], 50.0)

    def test_investment_negative_cash_flow(self) -> None:
        ev = self.evaluator.evaluate(
            {
                "goal": "Investing",
                "currency": "USD",
                "country": "United States",
                "city": "Austin",
                "property_category": "Residential",
                "property_subtype": "House",
                "area_value": 2000,
                "area_unit": "Square Feet (sq ft)",
                "asking_price": 500000,
                "max_budget": 600000,
                "expected_rent": 2000,
                "annual_operating_expenses": 10000,
                "financing_required": True,
                "loan_amount": 400000,
                "loan_interest_rate": 7.5,
                "loan_term_years": 30,
                "ownership_verified": True,
                "building_condition": "Good",
                "infrastructure_complete": True,
            }
        )
        self.assertLess(ev["financial"]["annual_cash_flow"], 0)
        fired_ids = {r["rule_id"] for r in ev["inference"].fired_rules}
        self.assertIn("INV-002", fired_ids)

    def test_zero_rental_income_contradiction(self) -> None:
        data = {
            "goal": "Investing",
            "investment_focus": "Rental Income",
            "currency": "PKR",
            "country": "Pakistan",
            "city": "Lahore",
            "asking_price": 15000000,
            "expected_rent": 0,
        }
        val = self.validator.validate(data)
        self.assertTrue(any("Rental Income" in c for c in val.contradictions))
        ev = self.evaluator.evaluate(data)
        fired_ids = {r["rule_id"] for r in ev["inference"].fired_rules}
        self.assertIn("INV-003", fired_ids)

    # 8-15: Missing & Invalid inputs
    def test_missing_price_location_area(self) -> None:
        val = self.validator.validate({"goal": "Buying", "currency": "PKR"})
        self.assertTrue(val.is_valid)
        self.assertGreaterEqual(len(val.missing_critical), 3)

    def test_invalid_negative_price_zero_area_invalid_pct_and_rate(self) -> None:
        val = self.validator.validate(
            {
                "goal": "Buying",
                "currency": "XYZ_BAD",
                "asking_price": -5000,
                "area_value": 0,
                "area_unit": "Square Feet (sq ft)",
                "loan_interest_rate": 150,
                "vacancy_rate_pct": -10,
            }
        )
        self.assertFalse(val.is_valid)
        self.assertGreaterEqual(len(val.errors), 5)

    # 16-19: Documentation, Legal & Structural Risks
    def test_unverified_and_missing_documentation_not_marked_safe(self) -> None:
        data = self._base_buying()
        data["ownership_verified"] = False
        ev = self.evaluator.evaluate(data)
        self.assertEqual(ev["risk"]["categories"]["Legal"]["level"], "High")
        fired_ids = {r["rule_id"] for r in ev["inference"].fired_rules}
        self.assertIn("BUY-003", fired_ids)

        data_none = self._base_buying()
        del data_none["ownership_verified"]
        ev_none = self.evaluator.evaluate(data_none)
        self.assertEqual(ev_none["risk"]["categories"]["Legal"]["level"], "Unknown / Unverified")

    def test_legal_litigation_and_high_structural_risk(self) -> None:
        data = self._base_buying()
        data["pending_litigation"] = True
        data["structural_cracks_or_foundation"] = True
        ev = self.evaluator.evaluate(data)
        self.assertEqual(ev["risk"]["categories"]["Legal"]["level"], "Critical")
        self.assertEqual(ev["risk"]["categories"]["Structural"]["level"], "High")
        fired_ids = {r["rule_id"] for r in ev["inference"].fired_rules}
        self.assertIn("RISK-001", fired_ids)
        self.assertIn("RISK-003", fired_ids)

    # 20: Multi-property comparison
    def test_multiple_property_comparison(self) -> None:
        p1 = self._base_buying()
        p1["label"] = "House A"
        p1["expected_rent"] = 120000
        p2 = self._base_buying()
        p2["label"] = "House B"
        p2["asking_price"] = 45000000  # over budget
        p2["expected_rent"] = 150000
        cmp_res = compare_properties([p1, p2])
        self.assertTrue(cmp_res["comparable"])
        self.assertEqual(len(cmp_res["items"]), 2)
        self.assertEqual(cmp_res["best_match"], "House A")

    # 21-24: Contradictions, Currency, Unit Conversions & Marla Standards
    def test_contradictory_inputs(self) -> None:
        val = self.validator.validate(
            {
                "goal": "Buying",
                "currency": "PKR",
                "financing_required": False,
                "loan_amount": 5000000,
                "occupancy_status": "Vacant",
                "current_rental_income": 40000,
                "ownership_verified": True,
                "missing_title_documents": True,
            }
        )
        self.assertGreaterEqual(len(val.contradictions), 3)

    def test_marla_conversion_standards(self) -> None:
        self.assertTrue(needs_marla_standard_clarification("Marla", None))
        sqft_trad, err1 = convert_area(10, "Marla", "Square Feet (sq ft)", marla_sqft=272.25)
        sqft_mod, err2 = convert_area(10, "Marla", "Square Feet (sq ft)", marla_sqft=250.0)
        sqft_lhr, err3 = convert_area(10, "Marla", "Square Feet (sq ft)", marla_sqft=225.0)
        self.assertIsNone(err1)
        self.assertIsNone(err2)
        self.assertIsNone(err3)
        self.assertEqual(sqft_trad, 2722.5)
        self.assertEqual(sqft_mod, 2500.0)
        self.assertEqual(sqft_lhr, 2250.0)

    # 25-28: Incomplete data, Rule conflict, No external market data
    def test_incomplete_data_and_no_market_data(self) -> None:
        ev = self.evaluator.evaluate({"goal": "Buying", "currency": "PKR", "asking_price": 10000000})
        self.assertLess(ev["data_completeness_pct"], 60.0)
        self.assertFalse(ev["valuation"]["has_comparable_data"])
        self.assertIn("Insufficient Comparable Data", ev["valuation"]["valuation_status"])

    def test_rule_conflict_detection(self) -> None:
        # Positive cash-on-cash alongside unverified ownership (critical)
        ev = self.evaluator.evaluate(
            {
                "goal": "Investing",
                "currency": "PKR",
                "country": "Pakistan",
                "city": "Islamabad",
                "area_value": 10,
                "area_unit": "Marla",
                "marla_sqft": 250,
                "asking_price": 10000000,
                "max_budget": 15000000,
                "expected_rent": 100000,
                "ownership_verified": False,
                "building_condition": "Good",
                "infrastructure_complete": True,
            }
        )
        self.assertTrue(len(ev["inference"].conflicts_detected) > 0)
        rec = generate_recommendation(ev)
        self.assertNotIn(rec["decision"], ("Strongly Suitable", "Suitable"))

    # 29-33: Rental & Loan Affordability, Extreme Values, Construction, Legal, Reports, DB
    def test_rental_and_loan_affordability_scenarios(self) -> None:
        aff = assess_affordability(
            {
                "asking_price": 20000000,
                "max_budget": 8000000,
                "available_down_payment": 5000000,
                "financing_required": True,
                "loan_amount": 15000000,
                "loan_interest_rate": 14.0,
                "loan_term_years": 20,
                "monthly_income": 500000,
                "monthly_expenses": 150000,
            }
        )
        self.assertTrue(aff["calculable"])
        self.assertEqual(aff["ltv_pct"], 75.0)
        self.assertIn("Conservative", aff["scenarios"])
        self.assertIn("Moderate", aff["scenarios"])
        self.assertIn("Aggressive", aff["scenarios"])

        ev_rent = self.evaluator.evaluate(
            {
                "goal": "Renting (Tenant)",
                "currency": "PKR",
                "country": "Pakistan",
                "city": "Rawalpindi",
                "monthly_rent": 90000,
                "max_monthly_rent_budget": 70000,
                "monthly_income": 200000,
            }
        )
        fired_ids = {r["rule_id"] for r in ev_rent["inference"].fired_rules}
        self.assertIn("RENT-001", fired_ids)
        self.assertIn("RENT-002", fired_ids)

    def test_extreme_values_sanity_flags(self) -> None:
        val = self.validator.validate(
            {
                "goal": "Investing",
                "currency": "USD",
                "asking_price": 500,
                "loan_interest_rate": 45.0,
                "expected_appreciation_pct": 40.0,
                "vacancy_rate_pct": 70.0,
            }
        )
        self.assertGreaterEqual(len(val.extreme_flags), 4)

    def test_pakistan_legal_checklist_and_construction_feasibility(self) -> None:
        chk = get_legal_checklist("Pakistan", goal="Buying")
        self.assertTrue(chk["jurisdiction_resolved"])
        doc_names = " ".join(d["document"] for d in chk["documents"])
        self.assertIn("Fard", doc_names)
        self.assertIn("Inteqal", doc_names)

        const = assess_construction_feasibility(
            {
                "land_cost": 10000000,
                "construction_cost": 15000000,
                "approval_cost": 500000,
                "contingency_pct": 10.0,
                "expected_selling_price": 35000000,
            }
        )
        self.assertTrue(const["calculable"])
        self.assertEqual(const["total_development_cost"], 27000000.0)
        self.assertGreater(const["gross_development_margin_pct"], 20.0)

    def test_reports_and_sqlite_persistence(self) -> None:
        ev = self.evaluator.evaluate(self._base_buying())
        rec = generate_recommendation(ev)
        exp = build_explanation(ev, rec)
        rg = ReportGenerator()

        pdf_bytes = rg.to_pdf_bytes(ev, rec, exp)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        csv_bytes = rg.to_csv_bytes(ev, rec, exp)
        self.assertIn(b"1_assessment_overview", csv_bytes)
        json_bytes = rg.to_json_bytes(ev, rec, exp)
        parsed = json.loads(json_bytes.decode("utf-8"))
        self.assertIn("22_disclaimer", parsed)
        html_bytes = rg.to_html_bytes(ev, rec, exp)
        self.assertIn(b"Real Estate Expert System", html_bytes)

        with tempfile.TemporaryDirectory() as tmpdir:
            db = AssessmentDatabase(db_path=Path(tmpdir) / "test.db")
            row_id = db.save_assessment("Test Islamabad House", ev["inputs"], {"suitability_score": ev["suitability_score"], "recommendation": rec["decision"], "confidence_level": ev["confidence_level"]})
            loaded = db.get_assessment(row_id)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["title"], "Test Islamabad House")


if __name__ == "__main__":
    unittest.main()
