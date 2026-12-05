import math

import pandas as pd
import pytest

from src import score


@pytest.mark.parametrize("value,expected", [(2.0, "Green"), (1.5, "Green"), (1.2, "Amber"), (0.8, "Red"), (math.nan, None)])
def test_current_ratio(value, expected):
    assert score.rate_current_ratio(value) == expected


@pytest.mark.parametrize("value,expected", [(4, "Green"), (3, "Green"), (1.5, "Amber"), (0.5, "Red")])
def test_cash_coverage(value, expected):
    assert score.rate_cash_coverage(value) == expected


@pytest.mark.parametrize("value,expected", [(0.10, "Green"), (0.0, "Green"), (-0.03, "Amber"), (-0.2, "Red")])
def test_operating_margin(value, expected):
    assert score.rate_operating_margin(value) == expected


@pytest.mark.parametrize("code,expected", [("unqualified", "Green"), ("qualified", "Amber"), ("disclaimer", "Red"), ("outstanding", "Red")])
def test_audit(code, expected):
    assert score.rate_audit(code) == expected


def test_risk_score_and_status():
    df = pd.DataFrame({
        "demarcation_code": ["GOOD", "BAD", "THIN"],
        "financial_year": [2024, 2024, 2024],
        "current_ratio": [2.0, 0.5, math.nan],
        "cash_coverage_months": [4.0, 0.2, math.nan],
        "operating_margin": [0.05, -0.3, math.nan],
        "audit_opinion_code": ["unqualified", "disclaimer", "qualified"],
    })
    out = score.score(df).set_index("demarcation_code")
    assert out.loc["GOOD", "risk_score"] == 0
    assert out.loc["GOOD", "risk_status"] == "Healthy"
    assert out.loc["BAD", "risk_score"] == 100
    assert out.loc["BAD", "risk_status"] == "At risk"
    assert out.loc["THIN", "risk_status"] == "Insufficient data"
