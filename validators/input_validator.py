"""Input Validation, Sanitization, Contradiction Detection, and Edge-Case Handling."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from data.unit_conversions import (
    SUPPORTED_UNITS,
    needs_marla_standard_clarification,
    normalize_unit,
)


SUPPORTED_CURRENCIES = {"PKR", "USD", "EUR", "GBP", "AED", "SAR", "CAD", "AUD", "INR"}


@dataclass
class ValidationResult:
    is_valid: bool
    sanitized_data: Dict[str, Any]
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    contradictions: List[str] = field(default_factory=list)
    ambiguities: List[str] = field(default_factory=list)
    missing_critical: List[str] = field(default_factory=list)
    extreme_flags: List[str] = field(default_factory=list)


class InputValidator:
    """Validates, sanitizes, and checks contradictions/ambiguities across user inputs."""

    @staticmethod
    def sanitize_text(value: Any, max_len: int = 300) -> str:
        if value is None:
            return ""
        text = str(value).strip()
        # Strip HTML/script tags and control chars
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        text = html.escape(text, quote=False)
        return text[:max_len]

    @staticmethod
    def _to_float(val: Any) -> Optional[float]:
        if val is None or val == "":
            return None
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    def validate(self, raw_inputs: Dict[str, Any]) -> ValidationResult:
        errors: List[str] = []
        warnings: List[str] = []
        contradictions: List[str] = []
        ambiguities: List[str] = []
        missing_critical: List[str] = []
        extreme_flags: List[str] = []

        data: Dict[str, Any] = {}
        for k, v in raw_inputs.items():
            if isinstance(v, str):
                data[k] = self.sanitize_text(v)
            else:
                data[k] = v

        goal = data.get("goal", "Buying")

        # 1. Currency check
        currency = data.get("currency")
        if currency:
            c_up = str(currency).strip().upper()
            if c_up not in SUPPORTED_CURRENCIES:
                errors.append(
                    f"Unsupported currency '{currency}'. Supported: {', '.join(sorted(SUPPORTED_CURRENCIES))}."
                )
            else:
                data["currency"] = c_up
        else:
            ambiguities.append("Currency is unspecified; amounts cannot be converted or benchmarked across currencies.")

        # 2. Numeric non-negative / positive checks
        non_neg_fields = [
            ("asking_price", "Property asking price", True),
            ("max_budget", "Maximum budget", True),
            ("available_down_payment", "Available down payment", False),
            ("monthly_rent", "Monthly rent", False),
            ("expected_rent", "Expected monthly rent", False),
            ("max_monthly_rent_budget", "Monthly rental budget", False),
            ("monthly_income", "Monthly income", False),
            ("monthly_expenses", "Monthly expenses", False),
            ("annual_operating_expenses", "Operating expenses", False),
            ("transaction_costs", "Transaction / closing costs", False),
            ("renovation_cost", "Renovation cost", False),
            ("bedrooms", "Bedrooms", False),
            ("bathrooms", "Bathrooms", False),
            ("property_age", "Property age", False),
            ("loan_amount", "Loan amount", False),
            ("land_cost", "Land cost", False),
            ("construction_cost", "Construction cost", False),
        ]
        for key, label, strictly_positive_if_present in non_neg_fields:
            if key in data and data[key] is not None and data[key] != "":
                num = self._to_float(data[key])
                if num is None:
                    errors.append(f"{label} must be a valid number.")
                elif num < 0:
                    errors.append(f"{label} cannot be negative ({num}).")
                elif strictly_positive_if_present and num == 0:
                    errors.append(f"{label} must be greater than zero.")
                else:
                    data[key] = num

        # 3. Area & Unit validation
        area_val = data.get("area_value")
        area_unit = data.get("area_unit")
        marla_sqft = self._to_float(data.get("marla_sqft"))
        if area_val is not None and area_val != "":
            num_area = self._to_float(area_val)
            if num_area is None:
                errors.append("Property area must be a valid number.")
            elif num_area <= 0:
                errors.append(f"Property area must be greater than zero (got {num_area}).")
            else:
                data["area_value"] = num_area
                if not area_unit:
                    ambiguities.append(
                        f"Area value ({num_area}) was provided without an area unit (e.g., sq ft, Marla, Kanal)."
                    )
                else:
                    norm_u = normalize_unit(str(area_unit))
                    if not norm_u:
                        errors.append(
                            f"Unrecognized area unit '{area_unit}'. Supported units: {', '.join(SUPPORTED_UNITS)}."
                        )
                    else:
                        data["area_unit"] = norm_u
                        if needs_marla_standard_clarification(norm_u, marla_sqft):
                            ambiguities.append(
                                f"Unit '{norm_u}' varies regionally (272.25, 250, or 225 sq ft/Marla). "
                                "Please specify the applicable regional Marla standard."
                            )

        # 4. Percentage & Rate bounds
        pct_fields = [
            ("loan_interest_rate", "Loan interest rate (%)", 0.0, 60.0),
            ("vacancy_rate_pct", "Vacancy rate (%)", 0.0, 100.0),
            ("expected_appreciation_pct", "Expected appreciation (%)", -50.0, 100.0),
            ("target_net_yield", "Target net yield (%)", 0.0, 100.0),
            ("contingency_pct", "Contingency (%)", 0.0, 100.0),
        ]
        for key, label, lo, hi in pct_fields:
            if key in data and data[key] is not None and data[key] != "":
                num = self._to_float(data[key])
                if num is None:
                    errors.append(f"{label} must be a valid number.")
                elif num < lo or num > hi:
                    errors.append(f"{label} must be between {lo}% and {hi}% (got {num}%).")
                else:
                    data[key] = num
                    if key == "loan_interest_rate" and num > 30.0:
                        extreme_flags.append(f"Very high interest rate ({num}%) — verify financing terms.")
                    if key == "expected_appreciation_pct" and num > 25.0:
                        extreme_flags.append(
                            f"Aggressive annual appreciation assumption ({num}%) — stress-test under conservative scenarios."
                        )

        # Loan term validation
        if data.get("loan_term_years") is not None and data.get("loan_term_years") != "":
            term = self._to_float(data.get("loan_term_years"))
            if term is None or term <= 0 or term > 50:
                errors.append("Loan term must be between 1 and 50 years.")
            else:
                data["loan_term_years"] = term
                if term > 35:
                    extreme_flags.append(f"Unusually long loan term ({term} years).")

        # 5. Missing Critical Inputs by Goal
        if not data.get("country") or not data.get("city"):
            missing_critical.append("Location (country and city) is missing; location & legal assessment will be limited.")
        if data.get("area_value") is None:
            missing_critical.append("Property area is missing; price-per-unit and valuation accuracy are reduced.")
        if goal in ("Buying", "Investing") and data.get("asking_price") is None:
            missing_critical.append("Property asking/purchase price is missing; financial and yield calculations are incomplete.")
        if goal == "Renting (Tenant)" and data.get("monthly_rent") is None:
            missing_critical.append("Monthly rent is missing.")

        # 6. Contradictory Inputs Detection
        asking = data.get("asking_price")
        budget = data.get("max_budget")
        if asking is not None and budget is not None and budget < asking and data.get("financing_required") is False:
            contradictions.append(
                f"Maximum budget ({budget:,.2f}) is lower than asking price ({asking:,.2f}) while financing is disabled."
            )

        if goal == "Investing" and data.get("investment_focus") == "Rental Income":
            exp_rent = data.get("expected_rent") or data.get("monthly_rent") or 0
            if exp_rent <= 0:
                contradictions.append(
                    "Investment focus is set to 'Rental Income', but expected rental income is zero or missing."
                )

        if data.get("construction_status") == "Completed / Ready to Move" and data.get("infrastructure_complete") is False:
            warnings.append(
                "Property is marked 'Completed / Ready to Move', yet area infrastructure is marked incomplete."
            )

        if data.get("financing_required") is False and (data.get("loan_amount") or 0) > 0:
            contradictions.append(
                "Financing is marked 'No / Cash Purchase', but a non-zero loan amount was entered."
            )

        if data.get("occupancy_status") == "Vacant" and (data.get("current_rental_income") or 0) > 0:
            contradictions.append(
                "Property is marked 'Vacant', yet current active rental income is reported."
            )

        if data.get("ownership_verified") is True and data.get("missing_title_documents") is True:
            contradictions.append(
                "Ownership is marked verified, yet missing title documents is also flagged."
            )

        # 7. Extreme Value Sanity Checks
        if asking is not None and asking < 1000:
            extreme_flags.append(f"Extremely low property price ({asking}); confirm currency/units (e.g., millions vs raw).")
        if data.get("vacancy_rate_pct") is not None and data["vacancy_rate_pct"] > 50:
            extreme_flags.append(f"Extremely high vacancy rate ({data['vacancy_rate_pct']}%).")

        return ValidationResult(
            is_valid=(len(errors) == 0),
            sanitized_data=data,
            errors=errors,
            warnings=warnings,
            contradictions=contradictions,
            ambiguities=ambiguities,
            missing_critical=missing_critical,
            extreme_flags=extreme_flags,
        )
