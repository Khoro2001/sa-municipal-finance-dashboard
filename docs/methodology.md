# Methodology

## Goal
Give a quick, evidence-based view of which South African municipalities are financially
healthy and which are at risk, using only public, audited data.

## Data source
[National Treasury – Municipal Money API](https://municipaldata.treasury.gov.za/) (OLAP "cubes"):

| Cube | Used for |
|---|---|
| `municipalities` | Names, province, category, population |
| `financial_position_v2` | Current assets, cash, current liabilities (balance sheet) |
| `incexp_v2` | Revenue, expenditure, depreciation, debt impairment, surplus/deficit |
| `audit_opinions` | Auditor-General audit outcome per year |

Only **Audited Actual** (`AUDA`) amounts for full financial years are used.
South African municipal financial years run **1 July – 30 June**; "2023/24" is stored as `financial_year = 2024`.

## Indicators

| Indicator | Formula | Why it matters |
|---|---|---|
| **Current ratio** | Current assets ÷ Current liabilities | Can the municipality pay bills due within 12 months? |
| **Cash coverage (months)** | Cash & equivalents ÷ (Monthly operating expenditure excl. depreciation and debt impairment) | How many months it could keep running on cash in the bank. Non-cash costs are excluded. |
| **Operating margin** | Operating surplus/(deficit) ÷ Total revenue | Is it spending more than it earns? |
| **Audit outcome** | Auditor-General opinion | Quality and reliability of financial management. |

## Traffic-light thresholds
Based on National Treasury's **MFMA Circular 71** ratio norms (current ratio norm 1.5–2:1,
cash coverage norm 1–3 months), simplified into three bands:

| Indicator | 🟢 Green | 🟠 Amber | 🔴 Red |
|---|---|---|---|
| Current ratio | ≥ 1.5 | 1.0 – 1.5 | < 1.0 |
| Cash coverage | ≥ 3 months | 1 – 3 months | < 1 month |
| Operating margin | ≥ 0% | −5% – 0% | < −5% |
| Audit outcome | Unqualified, no findings | Unqualified with emphasis of matter, or Qualified | Adverse, Disclaimer, or Outstanding |

## Overall risk score
- Green = 0 points, Amber = 1, Red = 2.
- **Risk score = points earned ÷ maximum possible points × 100** (0 = best, 100 = worst).
  Indicators with no data are left out rather than counted as zero, so the score stays fair.
- At least **2 of 4** indicators are needed, otherwise the status is *Insufficient data*.

| Risk score | Status |
|---|---|
| 0 – 25 | 🟢 Healthy |
| 26 – 50 | 🟠 Watch |
| 51 – 100 | 🔴 At risk |

The scorecard uses each municipality's **most recent year** with enough data.

## Limitations
- Audited results are published 12–18 months after year end, so the latest year may be incomplete.
- Municipalities that submit late or not at all have gaps; these show as *Insufficient data*
  or are rated red through an "Outstanding" audit opinion.
- The thresholds are a simplification for screening, not a formal credit rating.
- Municipal boundaries change over time (see the API's `demarcation_changes` cube); merged
  municipalities appear under their current codes only.

## Ideas for extension
- Add unauthorised, irregular, fruitless and wasteful expenditure (`uifwexp` cube) as a fifth indicator.
- Add debtor collection rate from the `aged_debtor_v2` cube.
- Map the scores geographically using Municipal Demarcation Board boundaries.
