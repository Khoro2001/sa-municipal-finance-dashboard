# Power BI build guide

Step-by-step instructions to build the dashboard in **Power BI Desktop** (free, Windows).
Expected time: about 1–2 hours.

## 1. Connect to the data

The report loads the processed CSVs straight from GitHub, so every monthly refresh of the
pipeline flows into Power BI when you press **Refresh**.

1. Open Power BI Desktop → **Get data** → **Web**.
2. Add each of these URLs (one at a time):
   - `https://raw.githubusercontent.com/Khoro2001/sa-municipal-finance-dashboard/main/data/processed/latest_scorecard.csv`
   - `https://raw.githubusercontent.com/Khoro2001/sa-municipal-finance-dashboard/main/data/processed/fact_municipal_health.csv`
   - `https://raw.githubusercontent.com/Khoro2001/sa-municipal-finance-dashboard/main/data/processed/dim_municipality.csv`
3. For each one click **Transform data** and check the column types:
   - `financial_year` → Whole number
   - `current_ratio`, `cash_coverage_months`, `operating_margin`, `risk_score` → Decimal number
   - `operating_margin` → format as Percentage
   - `population` → Whole number
4. **Close & Apply**.

## 2. Build the data model (star schema)

Open **Model view** and create these relationships:

| From (many) | To (one) | Column |
|---|---|---|
| `fact_municipal_health` | `dim_municipality` | `demarcation_code` |
| `latest_scorecard` | `dim_municipality` | `demarcation_code` |

Set cross-filter direction to **Single** (dimension filters fact).

## 3. Add the measures and theme

1. **Home → Enter data**, name the table `_Measures`, load it.
2. Copy each measure from [`powerbi/measures.dax`](../powerbi/measures.dax) into a **New measure** on `_Measures`.
3. **View → Themes → Browse for themes** → select [`powerbi/theme.json`](../powerbi/theme.json).

## 4. Build the report pages

### Page 1 – Overview
- **Cards:** Municipalities Scored, At Risk Count, Watch Count, Healthy Count, % Clean Audits.
- **Donut chart:** Legend = `latest_scorecard[risk_status]`, Values = Municipalities Scored.
  Colour the slices green / amber / red.
- **Clustered bar chart:** Y-axis = `dim_municipality[province]`, X-axis = Avg Risk Score.
  Conditional formatting on bar colour → Field value → **Risk Score Colour**.
- **Slicers:** `dim_municipality[province]`, `dim_municipality[category_name]`.

### Page 2 – Risk ranking (the traffic-light table)
- **Table:** municipality_name, province, financial_year_label, current_ratio, cash_coverage_months,
  operating_margin, audit_opinion, risk_score, risk_status (from `latest_scorecard`).
- Conditional formatting → **Background colour → Field value**:
  - `risk_status` → Status Colour
  - each indicator: rules based on the matching `*_rating` column (Green/Amber/Red).
- Sort by risk_score descending.

### Page 3 – Municipality drill-through
- Right-click page → **Drill through** field = `dim_municipality[municipality_name]`.
- **Line charts** over `financial_year_label`: current_ratio, cash_coverage_months, operating_margin
  (from `fact_municipal_health`). Add a constant line at 1.5 on the current ratio chart and at 1
  on the cash coverage chart (the Treasury norms).
- **Card:** latest audit_opinion; **Card:** risk_status.

### Page 4 – About
- Text box: data source, methodology summary (copy from [methodology.md](methodology.md)),
  and the refresh date from `data/processed/run_metadata.json`.

## 5. Save and share
1. Save as `powerbi/sa_municipal_finance_dashboard.pbix` and commit it to the repo.
2. Export screenshots of each page to `docs/images/` (they are shown in the README).
3. **Optional – publish online:** *File → Publish → Publish to Power BI*, then in the Power BI
   service *File → Embed report → Publish to web*. This needs a free Power BI account, which
   requires a work or school email address. If you don't have one, the screenshots and the
   `.pbix` file in the repo are enough for recruiters.
