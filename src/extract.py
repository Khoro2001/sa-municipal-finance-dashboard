"""Extract: download raw data from National Treasury's Municipal Money API.

The API is an OpenSpending/Babbage-style OLAP API. Docs:
https://municipaldata.treasury.gov.za/docs
"""
from __future__ import annotations

import logging
import time

import pandas as pd
import requests

from . import config

log = logging.getLogger(__name__)
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "sa-municipal-finance-dashboard (portfolio project)"


def _get(url: str, params: dict, retries: int = 3) -> dict:
    for attempt in range(1, retries + 1):
        try:
            resp = SESSION.get(url, params=params, timeout=config.REQUEST_TIMEOUT)
            if resp.status_code == 400:
                resp.raise_for_status()  # bad query: don't retry
            resp.raise_for_status()
            return resp.json()
        except requests.HTTPError:
            if resp.status_code == 400 or attempt == retries:
                raise
        except requests.RequestException:
            if attempt == retries:
                raise
        wait = 2 ** attempt
        log.warning("Request failed (attempt %s), retrying in %ss", attempt, wait)
        time.sleep(wait)
    raise RuntimeError("unreachable")


def _paged(url: str, params: dict, key: str) -> list[dict]:
    """Fetch every page of an aggregate/facts endpoint."""
    rows: list[dict] = []
    page = 1
    while True:
        data = _get(url, {**params, "page": page, "pagesize": config.PAGE_SIZE})
        batch = data.get(key, [])
        rows.extend(batch)
        if len(batch) < config.PAGE_SIZE:
            return rows
        page += 1


def aggregate(cube: str, cuts: dict, drilldown: list[str], aggregates: str = "amount.sum") -> pd.DataFrame:
    cut = "|".join(f"{k}:{v}" for k, v in cuts.items())
    params = {"cut": cut, "drilldown": "|".join(drilldown), "aggregates": aggregates}
    rows = _paged(f"{config.API_BASE}/{cube}/aggregate", params, "cells")
    return pd.DataFrame(rows)


def _line_items(cube: str, items: dict[str, str]) -> pd.DataFrame:
    """Audited amounts per municipality, year and line item."""
    frames = []
    for year in config.YEARS:
        for code in items:
            cuts = {
                "amount_type.code": config.AMOUNT_TYPE,
                "financial_year_end.year": year,
                "item.code": code,
                "period_length.length": "year",
            }
            drill = ["demarcation.code", "demarcation.label", "financial_year_end.year", "item.code"]
            try:
                df = aggregate(cube, cuts, drill)
            except requests.HTTPError:
                # Some cubes don't have a period_length dimension: retry without it.
                cuts.pop("period_length.length")
                df = aggregate(cube, cuts, drill)
            log.info("%s item %s year %s: %s rows", cube, code, year, len(df))
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def financial_position() -> pd.DataFrame:
    return _line_items("financial_position_v2", config.FINANCIAL_POSITION_ITEMS)


def income_expenditure() -> pd.DataFrame:
    return _line_items("incexp_v2", config.INCOME_EXPENDITURE_ITEMS)


def audit_opinions() -> pd.DataFrame:
    frames = []
    for year in config.YEARS:
        df = aggregate(
            "audit_opinions",
            {"financial_year_end.year": year},
            ["demarcation.code", "demarcation.label", "financial_year_end.year", "opinion.code", "opinion.label"],
            aggregates="_count",
        )
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def municipalities() -> pd.DataFrame:
    rows = _paged(f"{config.API_BASE}/municipalities/facts", {}, "data")
    return pd.DataFrame(rows)


def extract_all() -> dict[str, pd.DataFrame]:
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = {
        "municipalities": municipalities(),
        "financial_position": financial_position(),
        "income_expenditure": income_expenditure(),
        "audit_opinions": audit_opinions(),
    }
    for name, df in out.items():
        df.to_csv(config.RAW_DIR / f"{name}.csv", index=False)
        log.info("Saved raw %s: %s rows", name, len(df))
    return out
