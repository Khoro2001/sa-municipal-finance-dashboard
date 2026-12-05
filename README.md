# 🇿🇦 South African Municipal Finance Health Dashboard

![Refresh municipal data](https://github.com/Khoro2001/sa-municipal-finance-dashboard/actions/workflows/refresh-data.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811)
![License: MIT](https://img.shields.io/badge/License-MIT-green)

### 👉 [Open the live dashboard](https://khoro2001.github.io/sa-municipal-finance-dashboard/)

**Which South African municipalities are financially healthy, and which are at risk?**

This project answers that with public, audited data from National Treasury. An automated
Python pipeline downloads the data every month, works out four financial health indicators,
gives each municipality a **traffic-light risk score** (🟢 Healthy / 🟠 Watch / 🔴 At risk),
and feeds a Power BI dashboard.

---

## 📌 The business problem

South Africa has 257 municipalities responsible for water, electricity, refuse and roads.
Many struggle financially: they can't pay suppliers such as Eskom and water boards, they
run out of cash, or they receive poor audit outcomes. National and provincial treasuries,
investors, journalists and residents need a **quick, consistent way to see which
municipalities need attention first**.

This dashboard turns hundreds of financial statements into one ranked, colour-coded view.

## ✨ Key features

- **Automated data pipeline:** GitHub Actions runs the pipeline on the 1st of every month
  and commits the refreshed data back to the repo. No manual work needed.
- **Risk scoring model:** four indicators based on National Treasury's MFMA Circular 71
  norms, combined into one 0–100 risk score with a traffic-light status.
- **Star-schema data model:** a dimension table (municipalities) and fact tables
  (municipality × financial year), ready for BI tools.
- **Tested code:** unit tests, an end-to-end pipeline test, and a regression test against the City of
  Cape Town's real 2022/23 audited statements run before every refresh.
- **Data quality checks:** found and worked around mislabelled subtotal codes in the source API,
  flags impossible values (e.g. negative liabilities) instead of scoring them, and handles the
  one-year lag in audit outcomes (see [methodology](docs/methodology.md)).
- **Live web dashboard:** hosted on GitHub Pages, reading the latest data straight from this repo,
  so it updates itself after every monthly refresh.
- **Power BI assets:** DAX measures, report theme and a step-by-step build guide for the same report in Power BI.

## 🏗️ Architecture

```mermaid
flowchart LR
    A[National Treasury<br/>Municipal Money API] -->|extract.py| B[(data/raw<br/>CSV)]
    B -->|transform.py<br/>reshape + ratios| C[Indicators]
    C -->|score.py<br/>traffic lights| D[(data/processed<br/>star schema CSV)]
    D -->|fetch| E[Web dashboard<br/>GitHub Pages]
    D -->|Get data: Web| G[Power BI<br/>report]
    F[GitHub Actions<br/>monthly schedule] -.runs.-> A
```

## 📊 Indicators and scoring

| Indicator | Formula | 🟢 Green | 🟠 Amber | 🔴 Red |
|---|---|---|---|---|
| Current ratio | Current assets ÷ Current liabilities | ≥ 1.5 | 1.0 – 1.5 | < 1.0 |
| Cash coverage | Cash ÷ monthly cash operating costs | ≥ 3 months | 1 – 3 months | < 1 month |
| Operating margin | Surplus/(deficit) ÷ Revenue | ≥ 0% | −5% – 0% | < −5% |
| Audit outcome | Auditor-General opinion | Clean | Emphasis of matter / Qualified | Adverse / Disclaimer / Outstanding |

Green = 0 points, Amber = 1, Red = 2. **Risk score = points ÷ maximum possible × 100.**
0–25 = Healthy, 26–50 = Watch, 51–100 = At risk.
Full details, assumptions and limitations: [docs/methodology.md](docs/methodology.md).

## 🔎 Key findings (latest audited year, mostly 2024/25)

Based on 256 municipalities scored on the December 2026 data refresh:

- **59% of municipalities are "At risk"**, 20% are on "Watch" and only 21% are "Healthy".
- **Half can't cover their short-term bills:** 52% have a current ratio below 1.0, and 50% hold
  less than one month of cash for operating costs.
- **80% ran an operating deficit** before capital grants.
- **Only 16% received a clean audit** (unqualified with no findings); 27 municipalities received a
  disclaimer, adverse opinion, or had outstanding statements.
- **The Western Cape is the clear outlier:** average risk score 25 with 13% at risk, against more
  than 85% at risk in Gauteng, the Free State and Mpumalanga.
- **Metros:** Cape Town scores 0 (Healthy). Nelson Mandela Bay and eThekwini are on Watch.
  Johannesburg (87.5), Ekurhuleni, Tshwane, Mangaung and Buffalo City are At risk.

| Province | Municipalities | Avg risk score | % At risk |
|---|---|---|---|
| Western Cape | 30 | 25 | 13% |
| Eastern Cape | 39 | 53 | 49% |
| Limpopo | 27 | 53 | 44% |
| KwaZulu-Natal | 54 | 62 | 56% |
| Northern Cape | 31 | 68 | 77% |
| Gauteng | 11 | 69 | 91% |
| North West | 22 | 74 | 73% |
| Free State | 22 | 78 | 86% |
| Mpumalanga | 20 | 78 | 85% |

> Figures are regenerated automatically each month. The latest numbers are always in
> `data/processed/latest_scorecard.csv`; the table above is a snapshot from the first full run.

## 🖼️ Dashboard

**Live:** https://khoro2001.github.io/sa-municipal-finance-dashboard/

![Dashboard overview](docs/images/dashboard_overview.png)

| Risk ranking (filtered to Gauteng) | Drill-down: City of Johannesburg trend vs Treasury norms |
|---|---|
| ![Ranking](docs/images/dashboard_ranking.png) | ![Drill-down](docs/images/dashboard_drilldown.png) |

The web dashboard has filters (province, municipality type, status and search), KPI cards, a status
breakdown, average risk by province, a sortable traffic-light ranking table, and a 4-year trend
for any municipality you click.

The same report can be built in **Power BI Desktop** with the DAX measures and theme in `powerbi/`;
see [docs/powerbi_build_guide.md](docs/powerbi_build_guide.md).

## 📁 Project structure

```
sa-municipal-finance-dashboard/
├── .github/workflows/refresh-data.yml   # Monthly automated refresh (GitHub Actions)
├── src/
│   ├── config.py        # API settings, years, line-item codes
│   ├── extract.py       # Downloads data from the Municipal Money API (with retries + paging)
│   ├── transform.py     # Reshapes data and calculates the financial ratios
│   ├── score.py         # Traffic-light ratings and the overall risk score
│   └── pipeline.py      # Runs extract → transform → score → save
├── tests/               # Unit tests + end-to-end pipeline test (pytest)
├── data/
│   ├── raw/             # Untouched API responses
│   └── processed/       # Clean star-schema tables (feed the dashboards)
├── powerbi/
│   ├── measures.dax     # DAX measures used in the report
│   └── theme.json       # Report colour theme
└── docs/
    ├── index.html             # Live web dashboard (GitHub Pages)
    ├── images/                # Dashboard screenshots
    ├── methodology.md         # How indicators and scores are calculated
    ├── data_dictionary.md     # Every column explained
    └── powerbi_build_guide.md # Step-by-step dashboard build
```

## 🚀 Run it yourself

```bash
git clone https://github.com/Khoro2001/sa-municipal-finance-dashboard.git
cd sa-municipal-finance-dashboard
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m pytest -q            # run the tests
python -m src.pipeline         # download fresh data and rebuild data/processed/
python -m src.pipeline --offline   # rebuild from the saved raw files (no internet needed)
```

Outputs land in `data/processed/`:

| File | Grain |
|---|---|
| `dim_municipality.csv` | One row per municipality |
| `fact_municipal_health.csv` | One row per municipality per financial year |
| `latest_scorecard.csv` | Latest scored year per municipality, highest risk first |
| `run_metadata.json` | When the data was refreshed and summary counts |

## 🧠 Skills demonstrated

| Area | Where |
|---|---|
| API data extraction (pagination, retries, error handling) | `src/extract.py` |
| Data cleaning and reshaping with pandas | `src/transform.py` |
| Business rules and KPI design | `src/score.py`, `docs/methodology.md` |
| Dimensional modelling (star schema) | `data/processed/`, Power BI model |
| Automation / CI with GitHub Actions | `.github/workflows/refresh-data.yml` |
| Testing with pytest | `tests/` |
| Dashboard design and front-end (Chart.js) | `docs/index.html` |
| BI and DAX | `powerbi/` |
| Documentation | `docs/` |

## 🔭 Possible next steps

- Add irregular and wasteful expenditure (`uifwexp` cube) as a fifth indicator.
- Add debtor collection rates (`aged_debtor_v2` cube).
- Show the scores on a map of South Africa using Municipal Demarcation Board boundaries.

## 📚 Data source and disclaimer

Data: [National Treasury – Municipal Money](https://municipalmoney.gov.za/) and its
[open API](https://municipaldata.treasury.gov.za/). This is an independent portfolio project
for screening and learning purposes. It is not an official rating and is not affiliated
with National Treasury.

## 👤 Author

**Khoro2001** · [GitHub](https://github.com/Khoro2001)
