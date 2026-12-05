"""Score: turn indicators into traffic-light ratings and an overall risk score.

Thresholds are based on National Treasury's MFMA Circular 71 financial ratio
norms (current ratio norm 1.5-2:1; cash coverage norm 1-3 months), simplified
into green / amber / red bands. See docs/methodology.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

GREEN, AMBER, RED = "Green", "Amber", "Red"
POINTS = {GREEN: 0, AMBER: 1, RED: 2}

AUDIT_RATING = {
    "unqualified": GREEN,                     # clean audit
    "unqualified_emphasis_of_matter": AMBER,
    "qualified": AMBER,
    "adverse": RED,
    "disclaimer": RED,
    "outstanding": RED,                       # financial statements not submitted/audited
}


def rate_current_ratio(x: float) -> str | None:
    if pd.isna(x):
        return None
    return GREEN if x >= 1.5 else AMBER if x >= 1.0 else RED


def rate_cash_coverage(x: float) -> str | None:
    if pd.isna(x):
        return None
    return GREEN if x >= 3 else AMBER if x >= 1 else RED


def rate_operating_margin(x: float) -> str | None:
    if pd.isna(x):
        return None
    return GREEN if x >= 0 else AMBER if x >= -0.05 else RED


def rate_audit(code: str) -> str | None:
    if pd.isna(code):
        return None
    return AUDIT_RATING.get(code)


def overall_status(score: float, n_indicators: int) -> str:
    if n_indicators < 2 or pd.isna(score):
        return "Insufficient data"
    if score <= 25:
        return "Healthy"
    if score <= 50:
        return "Watch"
    return "At risk"


def score(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["current_ratio_rating"] = df["current_ratio"].map(rate_current_ratio)
    df["cash_coverage_rating"] = df["cash_coverage_months"].map(rate_cash_coverage)
    df["operating_margin_rating"] = df["operating_margin"].map(rate_operating_margin)
    df["audit_rating"] = df["audit_opinion_code"].map(rate_audit)

    rating_cols = ["current_ratio_rating", "cash_coverage_rating", "operating_margin_rating", "audit_rating"]
    points = df[rating_cols].apply(lambda col: col.map(POINTS))
    df["indicators_available"] = points.notna().sum(axis=1)
    max_points = df["indicators_available"] * 2
    # 0 = perfect health, 100 = every indicator red. Missing indicators are excluded.
    df["risk_score"] = np.where(max_points > 0, 100 * points.sum(axis=1) / max_points.replace(0, np.nan), np.nan)
    df["risk_score"] = df["risk_score"].round(1)
    df["risk_status"] = [overall_status(s, n) for s, n in zip(df["risk_score"], df["indicators_available"])]
    return df


def latest_scorecard(scored: pd.DataFrame) -> pd.DataFrame:
    """Most recent year with enough data for each municipality."""
    usable = scored[scored["indicators_available"] >= 2]
    latest = usable.sort_values("financial_year").groupby("demarcation_code").tail(1)
    return latest.sort_values("risk_score", ascending=False).reset_index(drop=True)
