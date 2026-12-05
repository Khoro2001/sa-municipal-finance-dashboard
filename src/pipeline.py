"""Run the full pipeline: extract -> transform -> score -> load (CSV).

Usage:
    python -m src.pipeline            # download fresh data from the API
    python -m src.pipeline --offline  # rebuild outputs from data/raw/*.csv
"""
from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timezone

import pandas as pd

from . import config, extract, score, transform

log = logging.getLogger("pipeline")


def load_raw() -> dict[str, pd.DataFrame]:
    return {p.stem: pd.read_csv(p, dtype={"item.code": str}) for p in config.RAW_DIR.glob("*.csv")}


def run(offline: bool = False) -> pd.DataFrame:
    raw = load_raw() if offline else extract.extract_all()

    dim_muni = transform.tidy_municipalities(raw["municipalities"])
    fin = transform.tidy_financials(raw["financial_position"], raw["income_expenditure"])
    fin = transform.add_indicators(fin)
    audit = transform.tidy_audit(raw["audit_opinions"])
    fact = fin.merge(audit, on=transform.KEY, how="outer")
    fact["municipality_name"] = fact["municipality_name"].fillna(
        fact["demarcation_code"].map(dim_muni.set_index("demarcation_code")["municipality_name"])
    )
    fact = score.score(fact)
    fact["financial_year_label"] = (fact["financial_year"] - 1).astype(str) + "/" + fact["financial_year"].astype(str).str[-2:]
    latest = score.latest_scorecard(fact)

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    dim_muni.to_csv(config.PROCESSED_DIR / "dim_municipality.csv", index=False)
    fact.sort_values(transform.KEY).to_csv(config.PROCESSED_DIR / "fact_municipal_health.csv", index=False)
    latest.to_csv(config.PROCESSED_DIR / "latest_scorecard.csv", index=False)

    meta = {
        "refreshed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "financial_years_requested": config.YEARS,
        "municipalities": int(dim_muni.shape[0]),
        "municipality_years_scored": int((fact["indicators_available"] >= 2).sum()),
        "status_counts_latest": latest["risk_status"].value_counts().to_dict(),
    }
    (config.PROCESSED_DIR / "run_metadata.json").write_text(json.dumps(meta, indent=2))
    log.info("Done: %s", meta)
    return fact


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="use existing raw CSVs instead of calling the API")
    run(offline=parser.parse_args().offline)


if __name__ == "__main__":
    main()
