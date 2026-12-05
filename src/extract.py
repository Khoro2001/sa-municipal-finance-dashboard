"""Extract: download raw data from National Treasury's Municipal Money API.

The API is an OpenSpending/Babbage-style OLAP API:
https://municipaldata.treasury.gov.za/docs

Query notes learned the hard way:
- String values in a cut must be quoted, e.g. item.code:"0120". Unquoted codes
  with leading zeros are parsed as integers and rejected with HTTP 400.
- Aggregate responses return rows in "cells" plus "total_cell_count";
  facts responses return rows in "data" plus "total_fact_count".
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
                # A bad query won't fix itself: fail fast with the API's own message.
                raise ValueError(f"API rejected query {resp.url}: {resp.text[:300]}")
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            if attempt == retries:
                raise
            wait = 2 ** attempt
            log.warning("Request failed (%s), retry %s in %ss", exc, attempt, wait)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def _paged(url: str, params: dict, rows_key: str, total_key: str) -> list[dict]:
    """Fetch every page of an aggregate or facts endpoint."""
    rows: list[dict] = []
    page = 1
    while True:
        data = _get(url, {**params, "page": page, "pagesize": config.PAGE_SIZE})
        batch = data.get(rows_key) or []
        rows.extend(batch)
        total = data.get(total_key, len(rows))
        if not batch or len(rows) >= total:
            return rows
        page += 1


def _fmt(value) -> str:
    return str(value) if isinstance(value, int) else f'"{value}"'


def aggregate(cube: str, cuts: dict, drilldown: list[str], aggregates: str = "amount.sum") -> pd.DataFrame:
    cut = "|".join(f"{k}:{_fmt(v)}" for k, v in cuts.items())
    params = {"cut": cut, "drilldown": "|".join(drilldown), "aggregates": aggregates}
    rows = _paged(f"{config.API_BASE}/{cube}/aggregate", params, "cells", "total_cell_count")
    return pd.DataFrame(rows)


def _all_line_items(cube: str) -> pd.DataFrame:
    """Every audited annual line item, per municipality and year."""
    frames = []
    drill = ["demarcation.code", "demarcation.label", "financial_year_end.year", "item.code"]
    for year in config.YEARS:
        cuts = {"amount_type.code": config.AMOUNT_TYPE, "financial_year_end.year": year, "period_length.length": "year"}
        df = aggregate(cube, cuts, drill)
        log.info("%s %s: %s rows", cube, year, len(df))
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def financial_position() -> pd.DataFrame:
    return _all_line_items("financial_position_v2")


def income_expenditure() -> pd.DataFrame:
    return _all_line_items("incexp_v2")


def audit_opinions() -> pd.DataFrame:
    frames = []
    drill = ["demarcation.code", "demarcation.label", "financial_year_end.year", "opinion.code", "opinion.label"]
    for year in config.YEARS:
        frames.append(aggregate("audit_opinions", {"financial_year_end.year": year}, drill, aggregates="_count"))
    return pd.concat(frames, ignore_index=True)


def municipalities() -> pd.DataFrame:
    rows = _paged(f"{config.API_BASE}/municipalities/facts", {}, "data", "total_fact_count")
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
