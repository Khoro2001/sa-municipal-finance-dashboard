"""Regression test using real audited figures for City of Cape Town, 2022/23,
as returned by the Municipal Money API (financial_position_v2 / incexp_v2, AUDA)."""
import pandas as pd
import pytest

from src import transform

FP = {  # item code -> amount (ZAR)
    "0120": 12593287722, "0130": 3607974722, "0140": 3449171677, "0150": 457735,
    "0160": 485906056, "0170": 88175091, "0180": 177230324,
    "0190": 20402203327,  # published current-assets subtotal (not used directly)
    "0320": 86721659025,  # TOTAL ASSETS despite the API label
    "0360": 1718820386, "0370": 527392258, "0380": 7766233934, "0390": 544663871,
    "0400": 1252532198, "0410": 39355868, "0420": 436146976,
    "0430": 12285145491,  # published current-liabilities subtotal
}
IE = {"2900": 54414470221, "3600": 3270480406, "4000": 3021667859, "4400": 52445477103, "4500": 1968993118}


def _raw(items):
    return pd.DataFrame(
        [["CPT", "Cape Town", 2023, code, amt] for code, amt in items.items()],
        columns=["demarcation.code", "demarcation.label", "financial_year_end.year", "item.code", "amount.sum"],
    )


def test_components_match_published_subtotals():
    df = transform.tidy_financials(_raw(FP), _raw(IE)).iloc[0]
    assert df["current_assets"] == pytest.approx(FP["0190"], rel=1e-6)
    assert df["current_liabilities"] == pytest.approx(FP["0430"], rel=1e-6)


def test_cape_town_ratios():
    df = transform.add_indicators(transform.tidy_financials(_raw(FP), _raw(IE))).iloc[0]
    assert df["current_ratio"] == pytest.approx(1.66, abs=0.01)
    # cash / ((52.45bn - 3.27bn - 3.02bn) / 12) ~= 3.27 months
    assert df["cash_coverage_months"] == pytest.approx(3.27, abs=0.02)
    assert df["operating_margin"] == pytest.approx(0.0362, abs=0.001)
