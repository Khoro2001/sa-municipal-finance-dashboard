"""Generate the Power BI Project (PBIP) for the SA Municipal Finance Health report.

Report-as-code: this script writes the semantic model (TMDL) and the report
(PBIR JSON) so the whole Power BI report lives in Git as readable text.

"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

NAME = "MunicipalHealth"
ROOT = Path(__file__).resolve().parent
REPORT = ROOT / f"{NAME}.Report"
MODEL = ROOT / f"{NAME}.SemanticModel"
RAW = "https://raw.githubusercontent.com/Khoro2001/sa-municipal-finance-dashboard/main/data/processed/"
S = "https://developer.microsoft.com/json-schemas/fabric"
NS = uuid.UUID("6f1c2c0e-5a2b-4c51-9a5e-3d1f00c0ffee")


def gid(*parts: str) -> str:
    """Stable GUID so regenerating the project produces no noise in Git diffs."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def write(path: Path, content) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, str):
        content = json.dumps(content, indent=2, ensure_ascii=False)
    path.write_text(content + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Semantic model (TMDL)
# ---------------------------------------------------------------------------
TABLES = {
    "dim_municipality": [
        ("demarcation_code", "string"), ("municipality_name", "string"), ("province", "string"),
        ("category_name", "string"), ("population", "int64"),
    ],
    "latest_scorecard": [
        ("demarcation_code", "string"), ("municipality_name", "string"), ("financial_year", "int64"),
        ("financial_year_label", "string"), ("current_ratio", "double"), ("cash_coverage_months", "double"),
        ("operating_margin", "double"), ("audit_opinion", "string"), ("audit_opinion_code", "string"),
        ("current_ratio_rating", "string"), ("cash_coverage_rating", "string"),
        ("operating_margin_rating", "string"), ("audit_rating", "string"),
        ("risk_score", "double"), ("risk_status", "string"),
    ],
    "fact_municipal_health": [
        ("demarcation_code", "string"), ("municipality_name", "string"), ("financial_year", "int64"),
        ("financial_year_label", "string"), ("current_ratio", "double"), ("cash_coverage_months", "double"),
        ("operating_margin", "double"), ("audit_opinion", "string"), ("audit_opinion_code", "string"),
        ("risk_score", "double"), ("risk_status", "string"),
    ],
}
M_TYPES = {"string": "type text", "int64": "Int64.Type", "double": "type number"}
FORMATS = {"operating_margin": "0.0%", "current_ratio": "0.00", "cash_coverage_months": "0.0", "risk_score": "0.0",
           "population": "#,0", "financial_year": "0"}

MEASURES = {
    "latest_scorecard": [
        ("Municipalities Scored", "DISTINCTCOUNT ( latest_scorecard[demarcation_code] )", "0"),
        ("Healthy Count", 'CALCULATE ( [Municipalities Scored], latest_scorecard[risk_status] = "Healthy" )', "0"),
        ("Watch Count", 'CALCULATE ( [Municipalities Scored], latest_scorecard[risk_status] = "Watch" )', "0"),
        ("At Risk Count", 'CALCULATE ( [Municipalities Scored], latest_scorecard[risk_status] = "At risk" )', "0"),
        ("% At Risk", "DIVIDE ( [At Risk Count], [Municipalities Scored] )", "0%"),
        ("Avg Risk Score", "AVERAGE ( latest_scorecard[risk_score] )", "0.0"),
        ("% Clean Audits",
         'DIVIDE ( CALCULATE ( COUNTROWS ( latest_scorecard ), latest_scorecard[audit_opinion_code] = "unqualified" ), '
         'CALCULATE ( COUNTROWS ( latest_scorecard ), NOT ISBLANK ( latest_scorecard[audit_opinion_code] ) ) )', "0%"),
        ("Status Colour",
         'SWITCH ( SELECTEDVALUE ( latest_scorecard[risk_status] ), "Healthy", "#2E9E5B", "Watch", "#E59A00", '
         '"At risk", "#D64545", "#9AA5B1" )', None),
        ("Risk Score Colour",
         'VAR s = [Avg Risk Score] RETURN SWITCH ( TRUE (), ISBLANK ( s ), "#9AA5B1", s <= 25, "#2E9E5B", '
         's <= 50, "#E59A00", "#D64545" )', None),
    ],
    "fact_municipal_health": [
        ("Current Ratio", "AVERAGE ( fact_municipal_health[current_ratio] )", "0.00"),
        ("Cash Coverage (months)", "AVERAGE ( fact_municipal_health[cash_coverage_months] )", "0.0"),
        ("Operating Margin", "AVERAGE ( fact_municipal_health[operating_margin] )", "0.0%"),
        ("Risk Score", "AVERAGE ( fact_municipal_health[risk_score] )", "0.0"),
        ("Current Ratio Norm", "1.5", "0.0"),
        ("Cash Coverage Norm", "1", "0.0"),
    ],
}


def q(name: str) -> str:
    return f"'{name}'" if any(c in name for c in " %()-") else name


def table_tmdl(table: str, cols: list[tuple[str, str]]) -> str:
    t = "\t"
    out = [f"table {table}", f"{t}lineageTag: {gid(table)}", ""]
    for mname, expr, fmt in MEASURES.get(table, []):
        out.append(f"{t}measure {q(mname)} = {expr}")
        if fmt:
            out.append(f"{t*2}formatString: {fmt}")
        out.append(f"{t*2}lineageTag: {gid(table, 'm', mname)}")
        out.append("")
    for col, dtype in cols:
        out.append(f"{t}column {col}")
        out.append(f"{t*2}dataType: {dtype}")
        if col in FORMATS:
            out.append(f"{t*2}formatString: {FORMATS[col]}")
        out.append(f"{t*2}lineageTag: {gid(table, col)}")
        out.append(f"{t*2}summarizeBy: none")
        out.append(f"{t*2}sourceColumn: {col}")
        if col == "financial_year_label":
            out.append(f"{t*2}sortByColumn: financial_year")
        out.append("")
        out.append(f"{t*2}annotation SummarizationSetBy = User")
        out.append("")
    names = ", ".join(f'"{c}"' for c, _ in cols)
    types = ", ".join(f'{{"{c}", {M_TYPES[d]}}}' for c, d in cols)
    m = [
        "let",
        f'    Source = Csv.Document(Web.Contents("{RAW}{table}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f"    Selected = Table.SelectColumns(Promoted, {{{names}}}, MissingField.UseNull),",
        "    Blanks = Table.ReplaceValue(Selected, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Selected)),",
        f'    Typed = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ]
    out.append(f"{t}partition {table} = m")
    out.append(f"{t*2}mode: import")
    out.append(f"{t*2}source =")
    out.extend(f"{t*4}{line}" for line in m)
    out.append("")
    return "\n".join(out)


def build_model() -> None:
    write(MODEL / "definition.pbism", {
        "$schema": f"{S}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}})
    write(MODEL / ".platform", {
        "$schema": f"{S}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("model")}})
    d = MODEL / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    refs = "\n".join(f"ref table {t}" for t in TABLES)
    write(d / "model.tmdl",
          "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
          "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
          "annotation PBI_QueryOrder = [\"dim_municipality\",\"latest_scorecard\",\"fact_municipal_health\"]\n\n"
          f"{refs}\n")
    for table, cols in TABLES.items():
        write(d / "tables" / f"{table}.tmdl", table_tmdl(table, cols))
    rels = []
    for fact in ("latest_scorecard", "fact_municipal_health"):
        rels.append(f"relationship {gid('rel', fact)}\n\tfromColumn: {fact}.demarcation_code\n"
                    f"\ttoColumn: dim_municipality.demarcation_code\n")
    write(d / "relationships.tmdl", "\n".join(rels))


# ---------------------------------------------------------------------------
# Report (PBIR)
# ---------------------------------------------------------------------------
def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def col(table: str, column: str) -> dict:
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}},
            "queryRef": f"{table}.{column}", "nativeQueryRef": column}


def measure(table: str, name: str) -> dict:
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
            "queryRef": f"{table}.{name}", "nativeQueryRef": name}


def title(text: str) -> dict:
    return {"title": [{"properties": {"show": lit(True), "text": lit(text)}}]}


def visual(name, vtype, x, y, w, h, roles: dict, heading=None, objects=None, z=0):
    v = {"visualType": vtype,
         "query": {"queryState": {role: {"projections": projs} for role, projs in roles.items()}},
         "drillFilterOtherVisuals": True}
    if objects:
        v["objects"] = objects
    if heading:
        v["visualContainerObjects"] = title(heading)
    return name, {
        "$schema": f"{S}/item/report/definition/visualContainer/1.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": v,
    }


def slicer(name, x, y, w, h, table, column, heading):
    return visual(name, "slicer", x, y, w, h, {"Values": [col(table, column)]}, heading,
                  objects={"data": [{"properties": {"mode": lit("Dropdown")}}]})


def card(name, x, y, w, h, m, heading):
    return visual(name, "card", x, y, w, h, {"Values": [measure("latest_scorecard", m)]}, heading)


LS, FACT, DIM = "latest_scorecard", "fact_municipal_health", "dim_municipality"
PAGES = {
    "overview": ("Overview", [
        slicer("slicerProvince", 20, 16, 300, 64, DIM, "province", "Province"),
        slicer("slicerCategory", 336, 16, 300, 64, DIM, "category_name", "Municipality type"),
        card("cardTotal", 20, 96, 236, 110, "Municipalities Scored", "Municipalities scored"),
        card("cardHealthy", 268, 96, 236, 110, "Healthy Count", "Healthy"),
        card("cardWatch", 516, 96, 236, 110, "Watch Count", "Watch"),
        card("cardRisk", 764, 96, 236, 110, "At Risk Count", "At risk"),
        card("cardAudit", 1012, 96, 248, 110, "% Clean Audits", "Clean audits"),
        visual("donutStatus", "donutChart", 20, 222, 420, 478,
               {"Category": [col(LS, "risk_status")], "Y": [measure(LS, "Municipalities Scored")]},
               "Status breakdown"),
        visual("barProvince", "clusteredBarChart", 456, 222, 804, 478,
               {"Category": [col(DIM, "province")], "Y": [measure(LS, "Avg Risk Score")]},
               "Average risk score by province (0 = healthy, 100 = all indicators red)",
               objects={"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {
                   "Expression": {"SourceRef": {"Entity": LS}}, "Property": "Risk Score Colour"}}}}}},
                   "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]}),
    ]),
    "ranking": ("Risk ranking", [
        slicer("slicerProvince2", 20, 16, 300, 64, DIM, "province", "Province"),
        slicer("slicerStatus", 336, 16, 300, 64, LS, "risk_status", "Status"),
        visual("tableRanking", "tableEx", 20, 96, 1240, 604, {"Values": [
            col(LS, "municipality_name"), col(DIM, "province"), col(LS, "financial_year_label"),
            col(LS, "current_ratio"), col(LS, "cash_coverage_months"), col(LS, "operating_margin"),
            col(LS, "audit_opinion"), col(LS, "risk_score"), col(LS, "risk_status")]},
            "Traffic-light ranking (latest audited year)",
            objects={"values": [{"properties": {"backColor": {"solid": {"color": {"expr": {"Measure": {
                "Expression": {"SourceRef": {"Entity": LS}}, "Property": "Status Colour"}}}}}},
                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                             "metadata": f"{LS}.risk_status"}}]}),
    ]),
    "trends": ("Municipality trends", [
        slicer("slicerMunicipality", 20, 16, 420, 64, DIM, "municipality_name", "Municipality"),
        card("cardScore", 456, 16, 260, 64, "Avg Risk Score", "Latest risk score"),
        visual("lineCurrentRatio", "lineChart", 20, 96, 620, 300,
               {"Category": [col(FACT, "financial_year_label")],
                "Y": [measure(FACT, "Current Ratio"), measure(FACT, "Current Ratio Norm")]},
               "Current ratio vs norm (1.5)"),
        visual("lineCash", "lineChart", 656, 96, 604, 300,
               {"Category": [col(FACT, "financial_year_label")],
                "Y": [measure(FACT, "Cash Coverage (months)"), measure(FACT, "Cash Coverage Norm")]},
               "Cash coverage in months vs norm (1)"),
        visual("lineMargin", "lineChart", 20, 412, 620, 288,
               {"Category": [col(FACT, "financial_year_label")], "Y": [measure(FACT, "Operating Margin")]},
               "Operating margin (norm: 0% or better)"),
        visual("lineRisk", "lineChart", 656, 412, 604, 288,
               {"Category": [col(FACT, "financial_year_label")], "Y": [measure(FACT, "Risk Score")]},
               "Risk score over time (lower is better)"),
    ]),
}


def build_report() -> None:
    write(REPORT / "definition.pbir", {
        "$schema": f"{S}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    write(REPORT / ".platform", {
        "$schema": f"{S}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("report")}})
    d = REPORT / "definition"
    write(d / "version.json", {"$schema": f"{S}/item/report/definition/versionMetadata/1.0.0/schema.json",
                               "version": "2.0.0"})
    theme = json.loads((ROOT / "theme.json").read_text())
    write(REPORT / "StaticResources" / "RegisteredResources" / "SAMunicipalHealth.json", theme)
    write(REPORT / "StaticResources" / "SharedResources" / "BaseThemes" / "CY24SU10.json",
          {"name": "CY24SU10", "dataColors": theme["dataColors"], "foreground": "#252423",
           "background": "#FFFFFF", "tableAccent": theme["tableAccent"]})
    write(d / "report.json", {
        "$schema": f"{S}/item/report/definition/report/1.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": "SAMunicipalHealth.json", "reportVersionAtImport": "5.61",
                            "type": "RegisteredResources"}},
        "layoutOptimization": "None",
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "SAMunicipalHealth.json", "path": "SAMunicipalHealth.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    })
    write(d / "pages" / "pages.json", {"$schema": f"{S}/item/report/definition/pagesMetadata/1.0.0/schema.json",
                                       "pageOrder": list(PAGES), "activePageName": "overview"})
    for page, (display, visuals) in PAGES.items():
        write(d / "pages" / page / "page.json", {
            "$schema": f"{S}/item/report/definition/page/1.0.0/schema.json",
            "name": page, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280})
        for i, (vname, body) in enumerate(visuals):
            body["position"]["z"] = i * 1000
            body["position"]["tabOrder"] = i * 1000
            write(d / "pages" / page / "visuals" / vname / "visual.json", body)


def main() -> None:
    for folder in (REPORT, MODEL):
        if folder.exists():
            shutil.rmtree(folder)
    build_model()
    build_report()
    write(ROOT / f"{NAME}.pbip", {
        "$schema": f"{S}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    write(ROOT / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print("Power BI project written to", ROOT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
