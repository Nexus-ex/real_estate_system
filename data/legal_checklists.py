"""Jurisdiction-aware legal documentation checklists."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


SUPPORTED_JURISDICTIONS = [
    "Pakistan",
    "United States",
    "United Kingdom",
    "United Arab Emirates",
    "Canada",
    "General / International",
]


def get_legal_checklist(
    country: Optional[str],
    goal: str = "Buying",
    property_category: str = "Residential",
) -> Dict[str, Any]:
    """Return jurisdiction-specific legal documentation checklist and advisory disclaimer."""
    if not country or not country.strip():
        return {
            "jurisdiction_resolved": False,
            "country": "Unspecified",
            "message": (
                "Jurisdiction (country/province) has not been specified. "
                "Please provide the country and local jurisdiction for tailored legal requirements."
            ),
            "documents": _general_checklist(goal, property_category),
            "disclaimer": _legal_disclaimer(),
        }

    c_norm = country.strip().lower()
    if "pakistan" in c_norm or c_norm in ("pk", "pak"):
        docs = _pakistan_checklist(goal, property_category)
        return {
            "jurisdiction_resolved": True,
            "country": "Pakistan",
            "message": (
                "Pakistan-specific legal documentation checklist (exact requirements vary by "
                "province, tehsil, cantonment, or housing authority such as CDA/LDA/KDA/PDA/DHA)."
            ),
            "documents": docs,
            "disclaimer": _legal_disclaimer(),
        }

    return {
        "jurisdiction_resolved": True,
        "country": country.strip(),
        "message": (
            f"General international legal checklist for {country.strip()}. "
            "Consult a licensed local real estate attorney for statutory and municipal specifics."
        ),
        "documents": _general_checklist(goal, property_category),
        "disclaimer": _legal_disclaimer(),
    }


def _pakistan_checklist(goal: str, property_category: str) -> List[Dict[str, str]]:
    docs = [
        {
            "document": "Registered Sale Deed (Registry / Bai Nama)",
            "purpose": "Primary registered conveyance instrument recorded with the Sub-Registrar.",
            "criticality": "Critical",
        },
        {
            "document": "Fard (Record of Rights / Jamabandi Extract)",
            "purpose": "Official Patwari / Arazi Record Centre ownership and share verification.",
            "criticality": "Critical",
        },
        {
            "document": "Inteqal (Mutation Entry)",
            "purpose": "Confirms revenue record transfer of title into the current owner's name.",
            "criticality": "Critical",
        },
        {
            "document": "Allotment / Transfer Letter & Society NOC",
            "purpose": "Required for housing societies or authorities (e.g., CDA, LDA, PDA, DHA, Bahria); confirms layout approval and zero dues.",
            "criticality": "Critical",
        },
        {
            "document": "Development Authority / Municipal Approval & Completion Certificate",
            "purpose": "Verifies approved building plan, zoning compliance, and authorized construction.",
            "criticality": "High",
        },
        {
            "document": "Property Tax Clearance & Utility Bills (WAPDA/LESCO/PESCO, SNGPL, WASA)",
            "purpose": "Confirms no unpaid excise/property tax or utility arrears.",
            "criticality": "High",
        },
        {
            "document": "Stamp Duty, CVT & Transfer Fee Calculation",
            "purpose": "Statutory registration, capital value tax, and withholding tax (FBR filer/non-filer rates).",
            "criticality": "High",
        },
        {
            "document": "CNIC & Biometric Verification + Non-Encumbrance / Litigation Search",
            "purpose": "Confirms seller identity, absence of court stays, bank mortgages, or liens.",
            "criticality": "Critical",
        },
    ]
    if "Rent" in goal or "Leas" in goal:
        docs.append(
            {
                "document": "Written Tenancy Agreement & Police/Tenant Registration",
                "purpose": "Defines rent, deposit, escalation, repair duties, and statutory tenant registration.",
                "criticality": "High",
            }
        )
    if "Commercial" in property_category or "Building" in goal or "Developing" in goal:
        docs.append(
            {
                "document": "Commercialization / Land-Use Conversion & Environmental NOC",
                "purpose": "Verifies permitted commercial/development use and utility load sanctions.",
                "criticality": "Critical",
            }
        )
    return docs


def _general_checklist(goal: str, property_category: str) -> List[Dict[str, str]]:
    docs = [
        {
            "document": "Title Deed / Ownership Certificate",
            "purpose": "Establishes legal chain of ownership.",
            "criticality": "Critical",
        },
        {
            "document": "Official Land Registry & Lien/Mortgage Search",
            "purpose": "Verifies absence of encumbrances, easements, liens, or pending litigation.",
            "criticality": "Critical",
        },
        {
            "document": "Zoning & Building Plan Approval / Occupancy Certificate",
            "purpose": "Confirms legal land use and permitted construction.",
            "criticality": "High",
        },
        {
            "document": "Property Tax & Utility Clearance Records",
            "purpose": "Ensures no unpaid municipal taxes or utility liabilities.",
            "criticality": "High",
        },
        {
            "document": "Boundary Survey & Seller Identity Verification",
            "purpose": "Confirms exact plot boundaries and authorized signatory.",
            "criticality": "High",
        },
        {
            "document": "Sale Agreement / Lease Agreement & Payment Receipts",
            "purpose": "Documents binding terms, contingencies, and auditable payment trail.",
            "criticality": "Critical",
        },
    ]
    if "Building" in goal or "Developing" in goal:
        docs.append(
            {
                "document": "Construction Permits & Utility Connection Approvals",
                "purpose": "Required prior to site mobilization.",
                "criticality": "Critical",
            }
        )
    return docs


def _legal_disclaimer() -> str:
    return (
        "Advisory Notice: This checklist is informational only and does not constitute legal advice "
        "or official title verification. Always engage a qualified property lawyer and verify original "
        "records with the relevant land authority or registry."
    )
