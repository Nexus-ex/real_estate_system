"""Responsive UI/UX CSS styling for the Streamlit Real Estate Expert System."""

from __future__ import annotations


DASHBOARD_CSS = """
<style>
  .re-header {
    background: linear-gradient(135deg, #0F172A 0%, #0F766E 100%);
    color: #FFFFFF;
    padding: 1.5rem 2rem;
    border-radius: 12px;
    margin-bottom: 1.25rem;
  }
  .re-header h1 {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 700;
    color: #FFFFFF;
  }
  .re-header p {
    margin: 0.35rem 0 0 0;
    color: #CCFBF1;
    font-size: 0.95rem;
  }
  .re-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
  }
  .badge {
    display: inline-block;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
  }
  .badge-critical { background: #FEE2E2; color: #991B1B; }
  .badge-high { background: #FFEDD5; color: #9A3412; }
  .badge-moderate { background: #FEF3C7; color: #92400E; }
  .badge-low { background: #DCFCE7; color: #166534; }
  .badge-unknown { background: #E2E8F0; color: #334155; }
</style>
"""
