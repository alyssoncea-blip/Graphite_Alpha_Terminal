"""
Graphite Alpha Terminal — Comprehensive Data Validation Suite
Runs inside Docker container against bronze/silver/gold layers.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BRONZE = Path("bronze")
SILVER = Path("silver")
GOLD = Path("gold")

ERRORS = []
WARNINGS = []
METRICS = {}

def log_error(msg):
    ERRORS.append(msg)
    print(f"[ERROR] {msg}")

def log_warning(msg):
    WARNINGS.append(msg)
    print(f"[WARN] {msg}")

def log_ok(msg):
    print(f"[OK] {msg}")

# ============================================================================
# 1. FILE SYSTEM & LAYER INTEGRITY
# ============================================================================
print("\n" + "="*70)
print("1. FILE SYSTEM & LAYER INTEGRITY")
print("="*70)

for layer in [BRONZE, SILVER, GOLD]:
    if not layer.exists():
        log_error(f"Layer directory missing: {layer}")
    else:
        files = list(layer.rglob("*.parquet"))
        total_size_mb = sum(f.stat().st_size for f in files) / (1024*1024)
        log_ok(f"{layer.name}: {len(files)} parquet files, {total_size_mb:.2f} MB")
        METRICS[f"{layer.name}_files"] = len(files)
        METRICS[f"{layer.name}_size_mb"] = round(total_size_mb, 2)

# ============================================================================
# 2. BRONZE LAYER VALIDATION
# ============================================================================
print("\n" + "="*70)
print("2. BRONZE LAYER VALIDATION")
print("="*70)

bronze_assets = {
    "equities/sp500_etf": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume"]},
    "equities/nasdaq_composite": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume"]},
    "equities/aapl": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume"]},
    "commodities/gold_futures": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume"]},
    "commodities/crude_oil_wti": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume"]},
    "crypto/btc_usd": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume"]},
    "risk/vix": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close"]},
    # FRED macro series use 'Value' column, not 'Close'
    "macro/fed_funds_rate": {"min_rows": 50, "req_cols": ["Date", "Value"]},
    "macro/cpi_us": {"min_rows": 50, "req_cols": ["Date", "Value"]},
    "macro/gdp_us": {"min_rows": 20, "req_cols": ["Date", "Value"]},
    "macro/unemployment": {"min_rows": 50, "req_cols": ["Date", "Value"]},
    "macro/treasury_10y": {"min_rows": 1000, "req_cols": ["Date", "Value"]},
    "macro/treasury_2y": {"min_rows": 1000, "req_cols": ["Date", "Value"]},
    "macro/dxy_fred": {"min_rows": 1000, "req_cols": ["Date", "Value"]},
    "crypto/fear_greed_index": {"min_rows": 100, "req_cols": ["Date", "score", "classification"]},
}

bronze_row_counts = {}
for asset, spec in bronze_assets.items():
    path = BRONZE / asset
    parquet_files = list(path.rglob("*.parquet"))
    if not parquet_files:
        log_error(f"Bronze asset missing: {asset}")
        continue
    df = pd.read_parquet(parquet_files[0])
    bronze_row_counts[asset] = len(df)
    
    if len(df) < spec["min_rows"]:
        log_error(f"Bronze {asset}: only {len(df)} rows (min {spec['min_rows']})")
    else:
        log_ok(f"Bronze {asset}: {len(df)} rows")
    
    missing_cols = [c for c in spec["req_cols"] if c not in df.columns]
    if missing_cols:
        log_error(f"Bronze {asset}: missing columns {missing_cols}")
    
    if "Date" in df.columns:
        null_dates = df["Date"].isna().sum()
        if null_dates > 0:
            log_error(f"Bronze {asset}: {null_dates} null dates")
        dup_dates = df["Date"].duplicated().sum()
        if dup_dates > 0:
            log_warning(f"Bronze {asset}: {dup_dates} duplicate dates")
    
    if "Close" in df.columns:
        neg_close = (df["Close"] <= 0).sum()
        if neg_close > 0:
            log_warning(f"Bronze {asset}: {neg_close} non-positive Close values")

METRICS["bronze_total_rows"] = sum(bronze_row_counts.values())

# ============================================================================
# 3. SILVER LAYER VALIDATION
# ============================================================================
print("\n" + "="*70)
print("3. SILVER LAYER VALIDATION")
print("="*70)

silver_assets = {
    "equities/sp500": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "equities/nasdaq": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "equities/aapl": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "equities/nvda": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "equities/msft": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "equities/tsla": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "equities/amzn": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "commodities/gold": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "commodities/oil": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "commodities/silver": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "commodities/gas": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "risk/vix": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "drawdown"]},
    "risk/dxy": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "drawdown"]},
    "macro/treasury_10y": {"min_rows": 1000, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "drawdown"]},
    "macro/treasury_2y": {"min_rows": 1000, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "drawdown"]},
    "macro/dxy_fred": {"min_rows": 1000, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "drawdown"]},
    # Macro at native frequency — NO volatility/drawdown/SMA
    "macro/cpi": {"min_rows": 50, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "yoy_change"]},
    "macro/fed_funds": {"min_rows": 50, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "yoy_change"]},
    "macro/unemployment": {"min_rows": 50, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "yoy_change"]},
    "macro/gdp": {"min_rows": 20, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "yoy_change"]},
    "crypto/btc": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "crypto/eth": {"min_rows": 1000, "req_cols": ["Date", "Open", "High", "Low", "Close", "Volume", "simple_return", "log_return", "cum_return", "volatility_21d", "sma_20", "sma_50", "drawdown"]},
    "sentiment/fear_greed": {"min_rows": 100, "req_cols": ["Date", "Close", "simple_return", "log_return", "cum_return", "yoy_change"]},
}

silver_row_counts = {}
silver_dfs = {}
for asset, spec in silver_assets.items():
    path = SILVER / f"{asset}.parquet"
    if not path.exists():
        log_error(f"Silver asset missing: {asset}")
        continue
    df = pd.read_parquet(path)
    silver_dfs[asset] = df
    silver_row_counts[asset] = len(df)
    
    if len(df) < spec["min_rows"]:
        log_error(f"Silver {asset}: only {len(df)} rows (min {spec['min_rows']})")
    else:
        log_ok(f"Silver {asset}: {len(df)} rows")
    
    missing_cols = [c for c in spec["req_cols"] if c not in df.columns]
    if missing_cols:
        log_error(f"Silver {asset}: missing columns {missing_cols}")
    
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], utc=True)
        null_dates = df["Date"].isna().sum()
        if null_dates > 0:
            log_error(f"Silver {asset}: {null_dates} null dates")
        dup_dates = df["Date"].duplicated().sum()
        if dup_dates > 0:
            log_warning(f"Silver {asset}: {dup_dates} duplicate dates")
        
        # Check for chronological order
        if not df["Date"].is_monotonic_increasing:
            log_error(f"Silver {asset}: dates NOT monotonically increasing")
    
    # Check for NaN in critical derived columns
    # Skip for yield/index series where returns are meaningless
    skip_return_check = asset.startswith("macro/treasury") or asset == "macro/dxy_fred"
    if not skip_return_check:
        for col in ["simple_return", "log_return", "cum_return"]:
            if col in df.columns:
                nan_pct = df[col].isna().mean() * 100
                if nan_pct > 50:
                    log_error(f"Silver {asset}: {col} has {nan_pct:.1f}% NaN")
                elif nan_pct > 5:
                    log_warning(f"Silver {asset}: {col} has {nan_pct:.1f}% NaN")

METRICS["silver_total_rows"] = sum(silver_row_counts.values())

# ============================================================================
# 4. FINANCIAL CALCULATIONS VALIDATION
# ============================================================================
print("\n" + "="*70)
print("4. FINANCIAL CALCULATIONS VALIDATION")
print("="*70)

# 4a. Returns validation
def validate_returns(df, asset_name):
    if "Close" not in df.columns or "simple_return" not in df.columns:
        return
    manual_sr = df["Close"].pct_change()
    diff = (manual_sr - df["simple_return"]).abs().dropna()
    max_diff = diff.max()
    if max_diff > 1e-10:
        log_error(f"Returns {asset_name}: max diff = {max_diff:.2e}")
    else:
        log_ok(f"Returns {asset_name}: simple_return correct (max diff {max_diff:.2e})")
    
    if "log_return" in df.columns:
        manual_lr = np.log(df["Close"] / df["Close"].shift(1))
        diff_lr = (manual_lr - df["log_return"]).abs().dropna()
        max_diff_lr = diff_lr.max()
        if max_diff_lr > 1e-10:
            log_error(f"Returns {asset_name}: log_return max diff = {max_diff_lr:.2e}")
        else:
            log_ok(f"Returns {asset_name}: log_return correct (max diff {max_diff_lr:.2e})")

for asset, df in silver_dfs.items():
    validate_returns(df, asset)

# 4b. Cumulative returns validation
for asset, df in silver_dfs.items():
    if "cum_return" not in df.columns or "log_return" not in df.columns:
        continue
    manual_cum = np.exp(df["log_return"].cumsum()) - 1
    diff = (manual_cum - df["cum_return"]).abs().dropna()
    max_diff = diff.max()
    if max_diff > 1e-6:
        log_error(f"CumReturn {asset}: max diff = {max_diff:.2e}")
    else:
        log_ok(f"CumReturn {asset}: correct (max diff {max_diff:.2e})")

# 4c. Volatility validation (annualized)
for asset, df in silver_dfs.items():
    if "volatility_21d" not in df.columns or "log_return" not in df.columns:
        continue
    manual_vol = df["log_return"].rolling(21, min_periods=10).std() * np.sqrt(252)
    diff = (manual_vol - df["volatility_21d"]).abs().dropna()
    max_diff = diff.max()
    if max_diff > 1e-6:
        log_error(f"Volatility {asset}: max diff = {max_diff:.2e}")
    else:
        log_ok(f"Volatility {asset}: 21d vol correct (max diff {max_diff:.2e})")

# 4d. Drawdown validation
for asset, df in silver_dfs.items():
    if "drawdown" not in df.columns or "Close" not in df.columns:
        continue
    cummax = df["Close"].cummax()
    manual_dd = (df["Close"] - cummax) / cummax
    diff = (manual_dd - df["drawdown"]).abs().dropna()
    max_diff = diff.max()
    if max_diff > 1e-10:
        log_error(f"Drawdown {asset}: max diff = {max_diff:.2e}")
    else:
        log_ok(f"Drawdown {asset}: correct (max diff {max_diff:.2e})")

# 4e. SMA validation
for asset, df in silver_dfs.items():
    if "sma_20" not in df.columns or "Close" not in df.columns:
        continue
    manual_sma20 = df["Close"].rolling(20, min_periods=10).mean()
    diff = (manual_sma20 - df["sma_20"]).abs().dropna()
    max_diff = diff.max()
    if max_diff > 1e-10:
        log_error(f"SMA20 {asset}: max diff = {max_diff:.2e}")
    else:
        log_ok(f"SMA20 {asset}: correct (max diff {max_diff:.2e})")
    
    if "sma_50" in df.columns:
        manual_sma50 = df["Close"].rolling(50, min_periods=25).mean()
        diff50 = (manual_sma50 - df["sma_50"]).abs().dropna()
        max_diff50 = diff50.max()
        if max_diff50 > 1e-10:
            log_error(f"SMA50 {asset}: max diff = {max_diff50:.2e}")
        else:
            log_ok(f"SMA50 {asset}: correct (max diff {max_diff50:.2e})")

# ============================================================================
# 5. GOLD LAYER VALIDATION
# ============================================================================
print("\n" + "="*70)
print("5. GOLD LAYER VALIDATION")
print("="*70)

# 5a. KPI Metrics
kpi_path = GOLD / "kpi_metrics.parquet"
if kpi_path.exists():
    kpi_df = pd.read_parquet(kpi_path)
    log_ok(f"KPI metrics: {len(kpi_df)} KPIs")
    METRICS["kpi_count"] = len(kpi_df)
    
    # Check dashboard distribution
    dash_counts = kpi_df["dashboard"].value_counts()
    expected_counts = {
        "D01_Executive": 6,
        "D02_Equities": 6,
        "D03_Macro": 7,  # Includes KPI_31 (2s10s spread)
        "D04_Commodities": 6,
        "D05_Crypto": 6,
    }
    for dash, expected in expected_counts.items():
        count = dash_counts.get(dash, 0)
        if count != expected:
            log_error(f"KPI {dash}: expected {expected}, got {count}")
        else:
            log_ok(f"KPI {dash}: {count} KPIs")
    
    # Check for NaN in sparklines
    null_spark = kpi_df["sparkline_data"].isna().sum()
    if null_spark > 0:
        log_warning(f"KPI: {null_spark} missing sparklines")
    
    # Check value_formatted completeness
    null_val = kpi_df["value_formatted"].isna().sum()
    if null_val > 0:
        log_error(f"KPI: {null_val} missing value_formatted")
else:
    log_error("KPI metrics parquet missing")

# 5b. Cross-Asset Correlation
corr_path = GOLD / "cross_asset_correlation.parquet"
if corr_path.exists():
    corr_df = pd.read_parquet(corr_path)
    log_ok(f"Correlation: {len(corr_df):,} records")
    METRICS["correlation_records"] = len(corr_df)
    
    # Check windows
    windows = corr_df["window"].value_counts()
    for w in ["30d", "90d", "252d"]:
        count = windows.get(w, 0)
        if count == 0:
            log_error(f"Correlation window {w}: 0 records")
        else:
            log_ok(f"Correlation window {w}: {count:,} records")
    
    # Check correlation bounds
    out_of_bounds = ((corr_df["correlation"] < -1.01) | (corr_df["correlation"] > 1.01)).sum()
    if out_of_bounds > 0:
        log_error(f"Correlation: {out_of_bounds} values outside [-1, 1]")
    else:
        log_ok("Correlation: all values within [-1, 1]")
    
    # Check for NaN correlations
    nan_corr = corr_df["correlation"].isna().sum()
    if nan_corr > 0:
        log_warning(f"Correlation: {nan_corr} NaN values")
else:
    log_error("Correlation parquet missing")

# 5c. Macro Regime
regime_path = GOLD / "macro_regime.parquet"
if regime_path.exists():
    regime_df = pd.read_parquet(regime_path)
    log_ok(f"Macro regime: {len(regime_df):,} records")
    METRICS["regime_records"] = len(regime_df)
    
    # Check regime categories
    valid_regimes = ["Expansion", "Slowdown", "Stagflation", "Recession", "Recovery", "Transitional", "Unknown"]
    invalid = regime_df[~regime_df["regime"].isin(valid_regimes)]
    if len(invalid) > 0:
        log_error(f"Regime: {len(invalid)} invalid regime values")
    else:
        log_ok("Regime: all values valid")
    
    # Check date continuity
    regime_df["Date"] = pd.to_datetime(regime_df["Date"], utc=True)
    date_diff = regime_df["Date"].diff().dropna()
    # Should be mostly 1 day; some weekends are expected for daily data
    # Macro data might have gaps; just check for massive gaps
    max_gap = date_diff.max()
    if max_gap > pd.Timedelta(days=7):
        log_warning(f"Regime: max date gap = {max_gap}")
    else:
        log_ok(f"Regime: max date gap = {max_gap}")
else:
    log_error("Macro regime parquet missing")

# ============================================================================
# 6. DATA QUALITY SUMMARY
# ============================================================================
print("\n" + "="*70)
print("6. DATA QUALITY SUMMARY")
print("="*70)

print(f"\nERRORS: {len(ERRORS)}")
for e in ERRORS:
    print(f"  - {e}")

print(f"\nWARNINGS: {len(WARNINGS)}")
for w in WARNINGS:
    print(f"  - {w}")

print(f"\nMETRICS:")
for k, v in METRICS.items():
    print(f"  {k}: {v}")

# Write report
report = {
    "errors": ERRORS,
    "warnings": WARNINGS,
    "metrics": METRICS,
    "status": "PASS" if len(ERRORS) == 0 else "FAIL",
}
reports_dir = Path("reports")
reports_dir.mkdir(exist_ok=True)
with open(reports_dir / "validation_report.json", "w") as f:
    json.dump(report, f, indent=2)

print(f"\n{'='*70}")
print(f"VALIDATION STATUS: {report['status']}")
print(f"{'='*70}")

sys.exit(0 if len(ERRORS) == 0 else 1)
