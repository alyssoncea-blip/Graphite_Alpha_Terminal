"""
validate_bronze.py
Institutional-grade Bronze layer data quality validation.
Generates a comprehensive data quality report.
"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

BRONZE_ROOT = Path("bronze")
REPORT_PATH = Path("reports/bronze_validation_report.md")

# ---------------------------------------------------------------------------
# SCHEMA DEFINITIONS
# ---------------------------------------------------------------------------

OHLCV_SCHEMA = {"Date", "Open", "High", "Low", "Close", "Volume"}
MACRO_SCALAR_SCHEMA = {"Date", "Value"}
SENTIMENT_SCHEMA = {"Date", "score", "classification"}

# Macro series from FRED use Value column; Yahoo treasury proxies use OHLCV
MACRO_SERIES_OHLCV = {"treasury_10y_proxy", "treasury_5y_proxy", "treasury_13w_proxy"}

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def scan_datasets() -> list[dict]:
    """Recursively scan bronze/ for all Parquet files."""
    datasets = []
    for parquet_file in BRONZE_ROOT.rglob("*.parquet"):
        # Skip CoinGecko supplemental files for main reporting
        rel = parquet_file.relative_to(BRONZE_ROOT)
        category = rel.parts[0] if len(rel.parts) > 0 else "unknown"
        name = rel.stem
        datasets.append({
            "path": parquet_file,
            "category": category,
            "name": name,
        })
    return datasets


def validate_dataset(ds: dict) -> dict:
    """Run quality checks on a single dataset."""
    path = ds["path"]
    result = {
        "name": ds["name"],
        "category": ds["category"],
        "path": str(path),
        "status": "PASS",
        "rows": 0,
        "columns": [],
        "date_min": None,
        "date_max": None,
        "missing_pct": 0.0,
        "duplicates": 0,
        "issues": [],
    }

    try:
        df = pd.read_parquet(path)
    except Exception as e:
        result["status"] = "ERROR"
        result["issues"].append(f"Cannot read Parquet: {e}")
        return result

    result["rows"] = len(df)
    result["columns"] = list(df.columns)

    if df.empty:
        result["status"] = "WARN"
        result["issues"].append("Dataset is empty (placeholder)")
        return result

    # Schema check — macro series use different schemas based on source
    cols = set(df.columns)
    if ds["category"] == "macro":
        if ds["name"] in MACRO_SERIES_OHLCV:
            expected = OHLCV_SCHEMA
        else:
            expected = MACRO_SCALAR_SCHEMA
    elif ds["category"] == "sentiment":
        expected = SENTIMENT_SCHEMA
    else:
        expected = OHLCV_SCHEMA

    missing_cols = expected - cols
    if missing_cols:
        result["status"] = "WARN"
        result["issues"].append(f"Missing expected columns: {missing_cols}")

    # Date analysis
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], utc=True)
        result["date_min"] = df["Date"].min().strftime("%Y-%m-%d")
        result["date_max"] = df["Date"].max().strftime("%Y-%m-%d")
        result["duplicates"] = int(df["Date"].duplicated().sum())
        if result["duplicates"] > 0:
            result["status"] = "WARN"
            result["issues"].append(f"{result['duplicates']} duplicate dates")
    else:
        result["status"] = "WARN"
        result["issues"].append("No Date column found")

    # Missing values (core columns only)
    core_cols = list(expected & cols)
    if core_cols:
        missing = df[core_cols].isnull().sum().sum()
        total = len(df) * len(core_cols)
        result["missing_pct"] = round((missing / total) * 100, 2) if total > 0 else 0.0
        if result["missing_pct"] > 5:
            result["status"] = "WARN"
            result["issues"].append(f"Missing values: {result['missing_pct']}%")

    # Range checks for OHLCV
    if "Close" in df.columns and pd.api.types.is_numeric_dtype(df["Close"]):
        bad_close = (df["Close"] <= 0).sum()
        if bad_close > 0:
            result["status"] = "WARN"
            result["issues"].append(f"{bad_close} rows with non-positive Close")

    if "High" in df.columns and "Low" in df.columns:
        bad_hl = (df["High"] < df["Low"]).sum()
        if bad_hl > 0:
            result["status"] = "WARN"
            result["issues"].append(f"{bad_hl} rows with High < Low")

    return result


def generate_report(results: list[dict]) -> str:
    """Generate Markdown quality report."""
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    warnings = sum(1 for r in results if r["status"] == "WARN")
    errors = sum(1 for r in results if r["status"] == "ERROR")
    total_rows = sum(r["rows"] for r in results)

    lines = [
        "# Bronze Layer Data Quality Validation Report",
        f"**Generated:** {now}",
        f"**Total Datasets:** {total}",
        f"**Total Rows:** {total_rows:,}",
        f"**Pass:** {passed} | **Warn:** {warnings} | **Error:** {errors}",
        "",
        "---",
        "",
        "## Summary by Category",
        "",
        "| Category | Datasets | Rows | Status |",
        "|----------|----------|------|--------|",
    ]

    categories = {}
    for r in results:
        cat = r["category"]
        if cat not in categories:
            categories[cat] = {"datasets": 0, "rows": 0, "statuses": []}
        categories[cat]["datasets"] += 1
        categories[cat]["rows"] += r["rows"]
        categories[cat]["statuses"].append(r["status"])

    for cat, info in sorted(categories.items()):
        status = "PASS" if all(s == "PASS" for s in info["statuses"]) else "WARN"
        lines.append(f"| {cat} | {info['datasets']} | {info['rows']:,} | {status} |")

    lines.extend([
        "",
        "---",
        "",
        "## Dataset Details",
        "",
    ])

    for r in results:
        lines.append(f"### {r['category']}/{r['name']}")
        lines.append(f"- **Path:** `{r['path']}`")
        lines.append(f"- **Status:** {r['status']}")
        lines.append(f"- **Rows:** {r['rows']:,}")
        lines.append(f"- **Columns:** {', '.join(r['columns'])}")
        if r["date_min"]:
            lines.append(f"- **Date Range:** {r['date_min']} to {r['date_max']}")
        if r["duplicates"]:
            lines.append(f"- **Duplicate Dates:** {r['duplicates']}")
        lines.append(f"- **Missing Values:** {r['missing_pct']}%")
        if r["issues"]:
            lines.append(f"- **Issues:**")
            for issue in r["issues"]:
                lines.append(f"  - {issue}")
        else:
            lines.append(f"- **Issues:** None")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## Recommendations",
        "",
    ])

    if errors > 0:
        lines.append("- **CRITICAL:** Fix errors before proceeding to Silver layer.")
    if warnings > 0:
        lines.append("- **WARNINGS:** Review warnings. Some may be acceptable (e.g., placeholders for missing API keys).")
    lines.append("- Ensure FRED_API_KEY is set to populate macroeconomic indicators.")
    lines.append("- Consider adding intraday data sources for volume profile and intraday volatility charts.")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("BRONZE LAYER VALIDATION")
    print("=" * 60)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    datasets = scan_datasets()
    print(f"Found {len(datasets)} datasets")

    results = []
    for ds in datasets:
        print(f"Validating {ds['category']}/{ds['name']} ...")
        result = validate_dataset(ds)
        results.append(result)

    report = generate_report(results)
    REPORT_PATH.write_text(report, encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"VALIDATION COMPLETE")
    print(f"Report saved to: {REPORT_PATH}")
    print("=" * 60)
    print(f"\n{report}")
