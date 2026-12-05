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

# ---------------------------------------------------------------------------
# Line items
# The API's item labels for subtotal rows don't line up with the codes that
# actually hold the subtotals (e.g. for financial_position_v2, code 0320 holds
# TOTAL ASSETS, not current liabilities). To stay robust we rebuild subtotals
# from their component lines, which were verified against Cape Town's audited
# statements (components sum exactly to the published totals).
# ---------------------------------------------------------------------------

# Statement of Financial Position (financial_position_v2)
CASH_CODES = ["0120"]  # Cash and cash equivalents
CURRENT_ASSET_CODES = ["0120", "0125", "0130", "0140", "0150", "0160", "0170", "0180"]
CURRENT_LIABILITY_CODES = ["0330", "0340", "0350", "0360", "0370", "0380", "0390", "0400", "0410", "0420"]

# Statement of Financial Performance (incexp_v2) - these totals are verified
TOTAL_REVENUE_CODE = "2900"      # Total Revenue (excluding capital transfers and contributions)
TOTAL_EXPENDITURE_CODE = "4400"  # Total Expenditure
OPERATING_SURPLUS_CODE = "4500"  # Surplus/(Deficit)
# Non-cash expenses excluded when calculating monthly cash costs
NON_CASH_EXPENSE_CODES = {
    "3500": "debt_impairment",
    "3600": "depreciation",
    "4000": "irrecoverable_debts_written_off",
}

REQUEST_TIMEOUT = 60
PAGE_SIZE = 5000
