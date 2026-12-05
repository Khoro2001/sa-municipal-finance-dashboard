"""Transform: reshape raw API output into tidy tables and calculate indicators."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

KEY = ["demarcation_code", "financial_year"]


def _wide_items(raw: pd.DataFrame) -> pd.DataFrame:
    """Long API output (one row per line item) -> one row per municipality-year, one column per item code."""
    df = raw.rename(columns={
        "demarcation.code": "demarcation_code",
        "demarcation.label": "municipality_name",
        "financial_year_end.year": "financial_year",
        "item.code": "item_code",
        "amount.sum": "amount",
    })
    df["item_code"] = df["item_code"].astype(str).str.zfill(4)
    wide = df.pivot_table(index=KEY + ["municipality_name"], columns="item_code", values="amount", aggfunc="sum")
    wide.columns.name = None
    return wide.reset_index()


def _sum_codes(wide: pd.DataFrame, codes: list[str]) -> pd.Series:
    present = [c for c in codes if c in wide.columns]
    if not present:
        return pd.Series(np.nan, index=wide.index)
    return wide[present].sum(axis=1, min_count=1)


def _code(wide: pd.DataFrame, code: str) -> pd.Series:
    return wide[code] if code in wide.columns else pd.Series(np.nan, index=wide.index)


def tidy_financials(fin_pos: pd.DataFrame, inc_exp: pd.DataFrame) -> pd.DataFrame:
    fp = _wide_items(fin_pos)
    fp_out = fp[KEY + ["municipality_name"]].copy()
    fp_out["cash_and_equivalents"] = _sum_codes(fp, config.CASH_CODES)
    fp_out["current_assets"] = _sum_codes(fp, config.CURRENT_ASSET_CODES)
    fp_out["current_liabilities"] = _sum_codes(fp, config.CURRENT_LIABILITY_CODES)

    ie = _wide_items(inc_exp)
    ie_out = ie[KEY + ["municipality_name"]].copy()
    ie_out["total_revenue"] = _code(ie, config.TOTAL_REVENUE_CODE)
    ie_out["total_expenditure"] = _code(ie, config.TOTAL_EXPENDITURE_CODE)
    ie_out["operating_surplus"] = _code(ie, config.OPERATING_SURPLUS_CODE)
    for code, name in config.NON_CASH_EXPENSE_CODES.items():
        ie_out[name] = _code(ie, code)
    ie_out["non_cash_expenses"] = _sum_codes(ie, list(config.NON_CASH_EXPENSE_CODES))

    merged = fp_out.merge(ie_out, on=KEY, how="outer", suffixes=("", "_ie"))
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
    # Non-cash items (depreciation, debt impairment, debts written off) are excluded.
    monthly_cash_costs = (df["total_expenditure"] - df["non_cash_expenses"].fillna(0)) / 12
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
