"""Configurable area unit conversion with regional Marla/Kanal standard awareness."""

from __future__ import annotations

from typing import Dict, Optional, Tuple


# Standard sq ft per unit (excluding Marla/Kanal which depend on regional standard)
BASE_SQFT_FACTORS: Dict[str, float] = {
    "Square Feet (sq ft)": 1.0,
    "Square Meters (sq m)": 10.7639104167,
    "Square Yards (sq yd)": 9.0,
    "Acres": 43560.0,
    "Hectares": 107639.104167,
}

# Regional Marla definitions (1 Kanal = 20 Marlas in all three Pakistani conventions)
MARLA_STANDARDS: Dict[str, float] = {
    "272.25 sq ft (Traditional / British Revenue Standard)": 272.25,
    "250.00 sq ft (Modern Housing Societies — e.g., Bahria/DHA)": 250.00,
    "225.00 sq ft (Lahore / Urban Municipal Standard)": 225.00,
}

SUPPORTED_UNITS = [
    "Square Feet (sq ft)",
    "Square Meters (sq m)",
    "Square Yards (sq yd)",
    "Marla",
    "Kanal",
    "Acres",
    "Hectares",
]

_UNIT_ALIASES: Dict[str, str] = {
    "sqft": "Square Feet (sq ft)",
    "sq ft": "Square Feet (sq ft)",
    "square feet": "Square Feet (sq ft)",
    "square feet (sq ft)": "Square Feet (sq ft)",
    "sqm": "Square Meters (sq m)",
    "sq m": "Square Meters (sq m)",
    "square meters": "Square Meters (sq m)",
    "square meters (sq m)": "Square Meters (sq m)",
    "sqyd": "Square Yards (sq yd)",
    "sq yd": "Square Yards (sq yd)",
    "square yards": "Square Yards (sq yd)",
    "square yards (sq yd)": "Square Yards (sq yd)",
    "marla": "Marla",
    "marlas": "Marla",
    "kanal": "Kanal",
    "kanals": "Kanal",
    "acre": "Acres",
    "acres": "Acres",
    "hectare": "Hectares",
    "hectares": "Hectares",
}


def normalize_unit(unit: Optional[str]) -> Optional[str]:
    if not unit or not isinstance(unit, str):
        return None
    key = unit.strip().lower()
    return _UNIT_ALIASES.get(key)


def needs_marla_standard_clarification(
    unit: Optional[str],
    marla_sqft: Optional[float],
) -> bool:
    norm = normalize_unit(unit)
    if norm in ("Marla", "Kanal") and (marla_sqft is None or marla_sqft <= 0):
        return True
    return False


def to_sqft(
    value: float,
    unit: str,
    marla_sqft: Optional[float] = None,
) -> Tuple[Optional[float], Optional[str]]:
    """Convert an area value to square feet. Returns (sqft_value, error_or_clarification)."""
    if value is None or value <= 0:
        return None, "Area value must be greater than zero."
    norm = normalize_unit(unit)
    if not norm:
        return None, f"Unrecognized area unit: '{unit}'."
    if norm in BASE_SQFT_FACTORS:
        return value * BASE_SQFT_FACTORS[norm], None
    if norm in ("Marla", "Kanal"):
        if marla_sqft is None or marla_sqft <= 0:
            return (
                None,
                f"Unit '{norm}' requires specifying the regional Marla standard "
                f"(e.g., 272.25, 250, or 225 sq ft per Marla).",
            )
        multiplier = marla_sqft if norm == "Marla" else (20.0 * marla_sqft)
        return value * multiplier, None
    return None, f"Unsupported area unit: '{unit}'."


def convert_area(
    value: float,
    from_unit: str,
    to_unit: str,
    marla_sqft: Optional[float] = None,
) -> Tuple[Optional[float], Optional[str]]:
    """Convert area between any two supported units."""
    sqft, err = to_sqft(value, from_unit, marla_sqft=marla_sqft)
    if err or sqft is None:
        return None, err
    norm_to = normalize_unit(to_unit)
    if not norm_to:
        return None, f"Unrecognized target area unit: '{to_unit}'."
    if norm_to in BASE_SQFT_FACTORS:
        return round(sqft / BASE_SQFT_FACTORS[norm_to], 4), None
    if norm_to in ("Marla", "Kanal"):
        if marla_sqft is None or marla_sqft <= 0:
            return (
                None,
                f"Target unit '{norm_to}' requires specifying the regional Marla standard.",
            )
        divisor = marla_sqft if norm_to == "Marla" else (20.0 * marla_sqft)
        return round(sqft / divisor, 4), None
    return None, f"Unsupported target area unit: '{to_unit}'."
