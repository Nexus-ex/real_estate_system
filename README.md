# Real Estate Expert System

An explainable, rule-based **Real Estate Expert System** built in Python with a modular knowledge base, hybrid forward/backward chaining inference engine, financial & valuation calculators, 5-category risk assessment, jurisdiction-aware legal checklists (including Pakistan Registry/Fard/Inteqal/Mutation/NOC terminology), 22-section multi-format report generation (PDF, CSV, JSON, HTML), and a 13-section Streamlit + Plotly dashboard.

## Architecture

- `app.py` — Streamlit application entrypoint.
- `knowledge_base/` — Separated JSON rules (`rules.json`), property taxonomy & configurable scoring weights (`property_taxonomy.json`), and `loader.py`.
- `validators/` — Input sanitization, invalid/missing/ambiguous/contradictory/extreme value detection (`input_validator.py`).
- `engine/` — Hybrid forward/backward chaining (`inference_engine.py`), adaptive questioning (`questioning_engine.py`), 5-category risk engine (`risk_engine.py`), configurable 0–100 property evaluator (`property_evaluator.py`), explainable recommendation engine (`recommendation_engine.py`), weighted property comparison (`comparison_engine.py`), and explanation builder (`explanation_engine.py`).
- `calculations/` — Investment yields/NOI/cash-flow/ROI/break-even (`financial.py`), 3-scenario affordability (`affordability.py`), multi-approach valuation (`valuation.py`), and construction/development feasibility (`construction.py`).
- `data/` — Regional-standard-aware area unit conversions (`unit_conversions.py`), jurisdiction-aware legal checklists (`legal_checklists.py`), and SQLite persistence (`database.py`).
- `reports/` — 22-section report generator exporting PDF (ReportLab), CSV, JSON, and printable HTML (`report_generator.py`).
- `interface/` — Responsive Streamlit UI components, Plotly charts, CSS styles, and all 13 dashboard sections.
- `tests/` — Comprehensive automated test suite (`test_expert_system.py`).

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
# or with pytest:
pytest -v
```
