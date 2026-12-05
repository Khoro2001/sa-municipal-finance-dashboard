# Data dictionary

## `data/processed/dim_municipality.csv` — one row per municipality
| Column | Description |
|---|---|
| demarcation_code | Official Municipal Demarcation Board code, e.g. `JHB`, `WC011` (primary key) |
| municipality_name | Short name |
| municipality_long_name | Full official name |
| province / province_code | Province name and code |
| category / category_name | A = Metropolitan, B = Local, C = District |
| miif_category | National Treasury MIIF classification (A, B1–B4, C1–C2) |
| website | Municipal website |
| population | Population figure published with the API |

## `data/processed/fact_municipal_health.csv` — one row per municipality per financial year
| Column | Description |
|---|---|
| demarcation_code, financial_year | Composite key. `financial_year` is the year the financial year ends (2024 = 2023/24) |
| financial_year_label | Display label, e.g. `2023/24` |
| municipality_name | Name from the API |
| current_assets, cash_and_equivalents, current_liabilities | Statement of Financial Position line items (ZAR, audited) |
| total_revenue, total_expenditure, operating_surplus | Statement of Financial Performance totals (ZAR, audited) |
| debt_impairment, depreciation, irrecoverable_debts_written_off, non_cash_expenses | Non-cash expenses, excluded from cash costs |
| current_ratio | current_assets ÷ current_liabilities |
| cash_coverage_months | cash ÷ monthly cash operating costs |
| operating_margin | operating_surplus ÷ total_revenue (decimal; 0.05 = 5%) |
| audit_opinion_code / audit_opinion | Auditor-General outcome |
| audit_financial_year | Year the audit outcome relates to (may be one year earlier than `financial_year`) |
| data_quality_flags | Reasons any ratio was left blank because the source value was impossible |
| *_rating | Green / Amber / Red rating per indicator |
| indicators_available | Number of indicators with data (0–4) |
| risk_score | 0 (healthy) – 100 (all red) |
| risk_status | Healthy / Watch / At risk / Insufficient data |

## `data/processed/latest_scorecard.csv`
Same columns as the fact table, filtered to each municipality's most recent year with at least
two indicators, sorted from highest to lowest risk.

## `data/processed/run_metadata.json`
When the pipeline last ran, which years it requested and a count of municipalities per status.

## `data/raw/*.csv`
Untouched API responses, kept so results can be reproduced and audited.
