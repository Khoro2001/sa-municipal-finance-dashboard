"""Transform: reshape raw API output into tidy tables and calculate indicators."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

KEY = ["demarcation_code", "financial_year"]


def _tidy_line_items(raw: pd.DataFrame, items: dict[str, str]) -> pd.DataFrame:
    """Long API output (one row per item) -> wide table (one row per municipality-year)."""
    if raw.empty:
        return pd.DataFrame(columns=KEY + ["municipality_name"] + list(items.values()))
    df = raw.rename(columns={
        "demarcation.code": "demarcation_code",
        "demarcation.label": "municipality_name",
        "financial_year_end.year": "financial_year",
        "item.code": "item_code",
        "amount.sum": "amount",
    })
    df["item_code"] = df["item_code"].astype(str).str.zfill(4)
    df["item"] = df["item_code"].map(items)
    df = df.dropna(subset=["item"])
    wide = df.pivot_table(index=KEY + ["municipality_name"], columns="item", values="amount", aggfunc="sum").reset_index()
    wide.columns.name = None
    for col in items.values():
        if col not in wide:
            wide[col] = np.nan
    return wide


def tidy_financials(fin_pos: pd.DataFrame, inc_exp: pd.DataFrame) -> pd.DataFrame:
    fp = _tidy_line_items(fin_pos, config.FINANCIAL_POSITION_ITEMS)
    ie = _tidy_line_items(inc_exp, config.INCOME_EXPENDITURE_ITEMS)
    merged = fp.merge(ie, on=KEY, how="outer", suffixes=("", "_ie"))
    merged["municipality_name"] = merged["municipality_name"].fillna(merged.pop("municipality_name_ie"))
    merged["financial_year"] = merged["financial_year"].astype(int)
    return merged


def _safe_div(a: pd.Series, b: pd.Series) -> pd.Series:
    b = b.where(b != 0)
    return a / b


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add the three financial health ratios."""
    df = df.copy()
    # Liquidity: can current assets cover bills due within 12 months?
    df["current_ratio"] = _safe_div(df["current_assets"], df["current_liabilities"])
    # Cash coverage: months of operating costs covered by cash on hand.
    # Non-cash items (depreciation, debt impairment) are excluded from costs.
    monthly_cash_costs = (
        df["total_expenditure"] - df["depreciation"].fillna(0) - df["debt_impairment"].fillna(0)
    ) / 12
    df["cash_coverage_months"] = _safe_div(df["cash_and_equivalents"], monthly_cash_costs)
    # Operating margin: surplus or deficit as a share of revenue.
    df["operating_margin"] = _safe_div(df["operating_surplus"], df["total_revenue"])
    return df


def tidy_audit(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return pd.DataFrame(columns=KEY + ["audit_opinion_code", "audit_opinion"])
    df = raw.rename(columns={
        "demarcation.code": "demarcation_code",
        "financial_year_end.year": "financial_year",
        "opinion.code": "audit_opinion_code",
        "opinion.label": "audit_opinion",
    })
    df["financial_year"] = df["financial_year"].astype(int)
    return df[KEY + ["audit_opinion_code", "audit_opinion"]].drop_duplicates(KEY, keep="last")


def tidy_municipalities(raw: pd.DataFrame) -> pd.DataFrame:
    cols = {
        "municipality.demarcation_code": "demarcation_code",
        "municipality.name": "municipality_name",
        "municipality.long_name": "municipality_long_name",
        "municipality.province_name": "province",
        "municipality.province_code": "province_code",
        "municipality.category": "category",
        "municipality.miif_category": "miif_category",
        "municipality.url": "website",
        "area": "population",
    }
    df = raw.rename(columns=cols)
    keep = [c for c in cols.values() if c in df.columns]
    df = df[keep].drop_duplicates("demarcation_code")
    category_names = {"A": "Metropolitan", "B": "Local", "C": "District"}
    if "category" in df:
        df["category_name"] = df["category"].map(category_names).fillna(df["category"])
    return df.sort_values("demarcation_code").reset_index(drop=True)
