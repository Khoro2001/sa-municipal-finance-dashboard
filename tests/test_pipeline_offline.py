"""End-to-end test of transform + score using small fake API responses."""
import pandas as pd

from src import config, pipeline


def _items(rows):
    return pd.DataFrame(rows, columns=["demarcation.code", "demarcation.label", "financial_year_end.year", "item.code", "amount.sum"])


def test_offline_pipeline(tmp_path, monkeypatch):
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    raw.mkdir()
    monkeypatch.setattr(config, "RAW_DIR", raw)
    monkeypatch.setattr(config, "PROCESSED_DIR", processed)

    pd.DataFrame({
        "municipality.demarcation_code": ["AAA", "BBB"],
        "municipality.name": ["Alpha", "Beta"],
        "municipality.long_name": ["Alpha Local Municipality", "Beta Local Municipality"],
        "municipality.province_name": ["Gauteng", "Limpopo"],
        "municipality.province_code": ["GT", "LIM"],
        "municipality.category": ["B", "B"],
        "municipality.miif_category": ["B1", "B4"],
        "municipality.url": ["", ""],
        "area": [100000, 50000],
    }).to_csv(raw / "municipalities.csv", index=False)

    _items([
        # current assets = 0120 + 0130 ; current liabilities = 0380 + 0400
        ["AAA", "Alpha", 2024, "0120", 200], ["AAA", "Alpha", 2024, "0130", 100],
        ["AAA", "Alpha", 2024, "0380", 60], ["AAA", "Alpha", 2024, "0400", 40],
        ["AAA", "Alpha", 2024, "0320", 999999],  # total assets: must NOT be read as liabilities
        ["BBB", "Beta", 2024, "0120", 5], ["BBB", "Beta", 2024, "0130", 45],
        ["BBB", "Beta", 2024, "0380", 100],
    ]).to_csv(raw / "financial_position.csv", index=False)

    _items([
        ["AAA", "Alpha", 2024, "2900", 1200], ["AAA", "Alpha", 2024, "4400", 1100], ["AAA", "Alpha", 2024, "4500", 100],
        ["AAA", "Alpha", 2024, "3600", 0],
        ["BBB", "Beta", 2024, "2900", 1000], ["BBB", "Beta", 2024, "4400", 1300], ["BBB", "Beta", 2024, "4500", -300],
    ]).to_csv(raw / "income_expenditure.csv", index=False)

    pd.DataFrame({
        "demarcation.code": ["AAA", "BBB"], "demarcation.label": ["Alpha", "Beta"],
        "financial_year_end.year": [2024, 2024],
        "opinion.code": ["unqualified", "disclaimer"], "opinion.label": ["Unqualified - No findings", "Disclaimer of opinion"],
        "_count": [1, 1],
    }).to_csv(raw / "audit_opinions.csv", index=False)

    fact = pipeline.run(offline=True).set_index("demarcation_code")

    assert fact.loc["AAA", "current_ratio"] == 3
    assert round(fact.loc["AAA", "cash_coverage_months"], 2) == round(200 / (1100 / 12), 2)
    assert fact.loc["AAA", "risk_status"] == "Healthy"
    assert fact.loc["BBB", "risk_status"] == "At risk"
    assert fact.loc["AAA", "financial_year_label"] == "2023/24"
    assert fact.loc["AAA", "data_quality_flags"] == ""
    for name in ["dim_municipality.csv", "fact_municipal_health.csv", "latest_scorecard.csv", "run_metadata.json"]:
        assert (processed / name).exists()
