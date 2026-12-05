"""Central configuration for the municipal finance pipeline."""
from datetime import date
from pathlib import Path

API_BASE = "https://municipaldata.treasury.gov.za/api/cubes"

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

# South African municipal financial years end on 30 June.
# Audited results are published with a lag of roughly 12-18 months,
# so we look back several years and keep whatever has been published.
_today = date.today()
LATEST_YEAR = _today.year if _today.month >= 7 else _today.year - 1
YEARS = list(range(LATEST_YEAR - 4, LATEST_YEAR + 1))

AMOUNT_TYPE = "AUDA"  # Audited Actual

# Line items used from the Statement of Financial Position (financial_position_v2)
FINANCIAL_POSITION_ITEMS = {
    "0110": "current_assets",
    "0120": "cash_and_equivalents",
    "0320": "current_liabilities",
}

# Line items used from the Statement of Financial Performance (incexp_v2)
INCOME_EXPENDITURE_ITEMS = {
    "2900": "total_revenue",
    "3500": "debt_impairment",
    "3600": "depreciation",
    "4400": "total_expenditure",
    "4500": "operating_surplus",
}

REQUEST_TIMEOUT = 60
PAGE_SIZE = 10000
