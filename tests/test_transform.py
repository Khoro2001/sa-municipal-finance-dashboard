import numpy as np
import pandas as pd

from src import transform


def test_audit_carried_forward_one_year_only():
    fin = pd.DataFrame({"demarcation_code": ["X", "X", "X"], "financial_year": [2023, 2024, 2025]})
    audit = pd.DataFrame({
        "demarcation_code": ["X"], "financial_year": [2023],
        "audit_opinion_code": ["qualified"], "audit_opinion": ["Qualified"], "audit_financial_year": [2023],
    })
    out = transform.attach_audit(fin, audit).set_index("financial_year")
    assert out.loc[2023, "audit_opinion_code"] == "qualified"
    assert out.loc[2024, "audit_opinion_code"] == "qualified"   # 1 year lag allowed
    assert out.loc[2024, "audit_financial_year"] == 2023
    assert pd.isna(out.loc[2025, "audit_opinion_code"])           # 2 years: too stale


def test_bad_source_values_flagged_not_scored():
    df = pd.DataFrame({
        "current_assets": [100.0], "current_liabilities": [-50.0], "cash_and_equivalents": [10.0],
        "total_expenditure": [120.0], "non_cash_expenses": [0.0],
        "operating_surplus": [5.0], "total_revenue": [125.0],
    })
    out = transform.add_indicators(df).iloc[0]
    assert np.isnan(out["current_ratio"])
    assert "non-positive current liabilities" in out["data_quality_flags"]
    assert out["cash_coverage_months"] == 1.0
