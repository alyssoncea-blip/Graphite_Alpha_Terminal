"""
transform_silver.py
Institutional-grade Silver layer transformations.

Reads Bronze Parquet files, normalizes schemas, computes derived metrics
(returns, volatility, drawdown, moving averages) for OHLCV assets.
Macro data is kept at native frequency (monthly/quarterly) — NO forward-fill.

A merge_asof helper is provided for joining macro data to daily price data
at query time, preserving temporal integrity.
"""
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=FutureWarning)

BRONZE = Path("bronze")
SILVER = Path("silver")

# ---------------------------------------------------------------------------
# CONFIGURATION MAP
# ---------------------------------------------------------------------------
# OHLCV datasets: (bronze_path, silver_name, category, value_col=None)
# Scalar datasets: (bronze_path, silver_name, category, value_col)
# Scalar datasets keep native frequency — NO interpolation to daily.

OHLCV_DATASETS = [
    # Equities
    ("equities/sp500_etf/sp500_etf.parquet", "sp500", "equities"),
    ("equities/nasdaq_composite/nasdaq_composite.parquet", "nasdaq", "equities"),
    ("equities/aapl/aapl.parquet", "aapl", "equities"),
    ("equities/nvda/nvda.parquet", "nvda", "equities"),
    ("equities/msft/msft.parquet", "msft", "equities"),
    ("equities/tsla/tsla.parquet", "tsla", "equities"),
    ("equities/amzn/amzn.parquet", "amzn", "equities"),
    # Sector ETFs
    ("sectors/sector_technology/sector_technology.parquet", "sector_technology", "sectors"),
    ("sectors/sector_energy/sector_energy.parquet", "sector_energy", "sectors"),
    ("sectors/sector_financials/sector_financials.parquet", "sector_financials", "sectors"),
    ("sectors/sector_healthcare/sector_healthcare.parquet", "sector_healthcare", "sectors"),
    ("sectors/sector_industrials/sector_industrials.parquet", "sector_industrials", "sectors"),
    ("sectors/sector_consumer_staples/sector_consumer_staples.parquet", "sector_consumer_staples", "sectors"),
    ("sectors/sector_consumer_discretionary/sector_consumer_discretionary.parquet", "sector_consumer_discretionary", "sectors"),
    ("sectors/sector_utilities/sector_utilities.parquet", "sector_utilities", "sectors"),
    ("sectors/sector_real_estate/sector_real_estate.parquet", "sector_real_estate", "sectors"),
    ("sectors/sector_materials/sector_materials.parquet", "sector_materials", "sectors"),
    # Market Breadth proxies
    ("breadth/russell_2000/russell_2000.parquet", "russell_2000", "breadth"),
    ("breadth/nasdaq_100/nasdaq_100.parquet", "nasdaq_100", "breadth"),
    # Commodities
    ("commodities/gold_futures/gold_futures.parquet", "gold", "commodities"),
    ("commodities/crude_oil_wti/crude_oil_wti.parquet", "oil", "commodities"),
    ("commodities/silver_futures/silver_futures.parquet", "silver", "commodities"),
    ("commodities/natural_gas_futures/natural_gas_futures.parquet", "gas", "commodities"),
    # Risk
    ("risk/vix/vix.parquet", "vix", "risk"),
    ("risk/vix3m/vix3m.parquet", "vix3m", "risk"),
    ("risk/dxy/dxy.parquet", "dxy", "risk"),
    # Macro (daily — treasury yields from Yahoo proxies with OHLCV)
    ("macro/treasury_10y_proxy/treasury_10y_proxy.parquet", "treasury_10y_proxy", "macro"),
    ("macro/treasury_5y_proxy/treasury_5y_proxy.parquet", "treasury_5y_proxy", "macro"),
    ("macro/treasury_13w_proxy/treasury_13w_proxy.parquet", "treasury_13w_proxy", "macro"),
    # Crypto
    ("crypto/btc_usd/btc_usd.parquet", "btc", "crypto"),
    ("crypto/eth_usd/eth_usd.parquet", "eth", "crypto"),
]

# Scalar (macro/sentiment) datasets — kept at native frequency
SCALAR_DATASETS = [
    # Macro (monthly/quarterly)
    ("macro/cpi_us/cpi_us.parquet", "cpi", "macro", "Value"),
    ("macro/core_cpi_us/core_cpi_us.parquet", "core_cpi", "macro", "Value"),
    ("macro/fed_funds_rate/fed_funds_rate.parquet", "fed_funds", "macro", "Value"),
    ("macro/unemployment/unemployment.parquet", "unemployment", "macro", "Value"),
    ("macro/gdp_us/gdp_us.parquet", "gdp", "macro", "Value"),
    ("macro/real_gdp_us/real_gdp_us.parquet", "real_gdp", "macro", "Value"),
    ("macro/dxy_fred/dxy_fred.parquet", "dxy_fred", "macro", "Value"),
    ("macro/treasury_10y/treasury_10y.parquet", "treasury_10y", "macro", "Value"),
    ("macro/treasury_2y/treasury_2y.parquet", "treasury_2y", "macro", "Value"),
    ("macro/treasury_3y/treasury_3y.parquet", "treasury_3y", "macro", "Value"),
    ("macro/treasury_5y/treasury_5y.parquet", "treasury_5y", "macro", "Value"),
    ("macro/treasury_7y/treasury_7y.parquet", "treasury_7y", "macro", "Value"),
    # Sentiment
    ("crypto/fear_greed_index/fear_greed_index.parquet", "fear_greed", "sentiment", "score"),
]

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def load_bronze(path: Path) -> pd.DataFrame:
    if not path.exists():
        print(f"  [SKIP] Bronze file not found: {path}")
        return pd.DataFrame()
    df = pd.read_parquet(path)
    if df.empty:
        print(f"  [SKIP] Empty bronze file: {path}")
        return pd.DataFrame()
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    return df


def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure standard OHLCV columns exist."""
    required = ["Date", "Open", "High", "Low", "Close", "Volume"]
    for col in required:
        if col not in df.columns:
            df[col] = np.nan
    return df[required].copy()


def normalize_scalar(df: pd.DataFrame, value_col: str, name: str) -> pd.DataFrame:
    """Scalar data (macro, sentiment) has Date + value_col. Keep native frequency."""
    if value_col not in df.columns:
        raise ValueError(f"Column '{value_col}' not found in {name}. Available: {list(df.columns)}")
    df = df[["Date", value_col]].copy()
    df = df.rename(columns={value_col: "Close"})
    df["_frequency"] = "native"
    return df


def compute_derived_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Add daily log-returns, cumulative returns, rolling volatility, drawdown, MA.
    Only meaningful for OHLCV/trading data."""
    df = df.sort_values("Date").reset_index(drop=True)

    # Time partitions (derived — belongs in Silver, not Bronze)
    df["year"] = df["Date"].dt.year
    df["month"] = df["Date"].dt.month
    df["quarter"] = df["Date"].dt.quarter
    df["day_of_week"] = df["Date"].dt.dayofweek

    # Daily log return
    df["log_return"] = np.log(df["Close"] / df["Close"].shift(1))

    # Simple return (for P&L display)
    df["simple_return"] = df["Close"].pct_change()

    # Cumulative return from first date
    first_close = df["Close"].iloc[0]
    df["cum_return"] = (df["Close"] / first_close) - 1.0

    # Rolling volatility (annualized, 21-day window)
    df["volatility_21d"] = df["log_return"].rolling(window=21, min_periods=10).std() * np.sqrt(252)

    # Rolling volatility (annualized, 252-day window)
    df["volatility_252d"] = df["log_return"].rolling(window=252, min_periods=126).std() * np.sqrt(252)

    # Running maximum and drawdown
    df["running_max"] = df["Close"].cummax()
    df["drawdown"] = (df["Close"] - df["running_max"]) / df["running_max"]

    # Moving averages
    df["sma_20"] = df["Close"].rolling(window=20, min_periods=10).mean()
    df["sma_50"] = df["Close"].rolling(window=50, min_periods=25).mean()
    df["sma_200"] = df["Close"].rolling(window=200, min_periods=100).mean()

    # Z-score (252-day)
    df["zscore_252"] = (df["Close"] - df["Close"].rolling(252, min_periods=126).mean()) / df["Close"].rolling(252, min_periods=126).std()

    return df


def compute_derived_scalar(df: pd.DataFrame) -> pd.DataFrame:
    """Minimal derived metrics for scalar macro data at native frequency.
    Only compute period-over-period change — no drawdown, vol, or SMA."""
    df = df.sort_values("Date").reset_index(drop=True)

    # Period-over-period change (month-over-month for CPI, quarter-over-quarter for GDP)
    df["simple_return"] = df["Close"].pct_change()
    df["log_return"] = np.log(df["Close"] / df["Close"].shift(1))

    # Cumulative change from first observation
    first_val = df["Close"].iloc[0]
    df["cum_return"] = (df["Close"] / first_val) - 1.0

    # YoY change (12 periods for monthly, 4 for quarterly)
    # We store this as yoy_change for macro clarity
    df["yoy_change"] = df["Close"].pct_change(12)

    return df


def save_silver(df: pd.DataFrame, name: str, category: str):
    out_dir = SILVER / category
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{name}.parquet"
    df.to_parquet(out_path, index=False, engine="pyarrow")
    print(f"  [OK] Silver {category}/{name}: {len(df)} rows -> {out_path}")


def merge_macro_to_daily(macro_df: pd.DataFrame, daily_df: pd.DataFrame, macro_col: str = "Close") -> pd.DataFrame:
    """Merge macro data (native frequency) to daily price data using merge_asof.
    This is the correct way to join macro indicators to daily data without forward-fill corruption.
    
    Usage:
        cpi = load_silver("cpi", "macro")
        sp500 = load_silver("sp500", "equities")
        merged = merge_macro_to_daily(cpi, sp500, macro_col="Close")
        # merged now has sp500 daily data + cpi value for each day (ffill'd at join time only)
    """
    macro_sorted = macro_df[["Date", macro_col]].sort_values("Date").rename(columns={macro_col: f"macro_{macro_col}"})
    daily_sorted = daily_df.sort_values("Date")
    
    merged = pd.merge_asof(
        daily_sorted,
        macro_sorted,
        on="Date",
        direction="backward"
    )
    return merged


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("SILVER LAYER TRANSFORMATIONS")
    print("=" * 60)

    # -----------------------------------------------------------------------
    # DATA QUALITY GATE: Validate Bronze before proceeding
    # -----------------------------------------------------------------------
    print("\n[QUALITY GATE] Validating Bronze layer ...")
    bronze_errors = []
    bronze_warnings = []
    for bronze_rel, name, category in OHLCV_DATASETS:
        bronze_path = BRONZE / bronze_rel
        if not bronze_path.exists():
            bronze_errors.append(f"Missing Bronze file: {bronze_path}")
            continue
        try:
            df = pd.read_parquet(bronze_path)
            if df.empty:
                bronze_warnings.append(f"Empty Bronze file: {bronze_path}")
                continue
            if "Date" not in df.columns:
                bronze_errors.append(f"No Date column in {bronze_path}")
            # Check for critical NaN in Close
            if "Close" in df.columns:
                nan_pct = df["Close"].isna().mean() * 100
                if nan_pct > 50:
                    bronze_errors.append(f"{bronze_path}: {nan_pct:.1f}% NaN in Close")
        except Exception as e:
            bronze_errors.append(f"Cannot read {bronze_path}: {e}")

    for bronze_rel, name, category, value_col in SCALAR_DATASETS:
        bronze_path = BRONZE / bronze_rel
        if not bronze_path.exists():
            bronze_warnings.append(f"Missing Bronze file (optional): {bronze_path}")
            continue
        try:
            df = pd.read_parquet(bronze_path)
            if df.empty:
                bronze_warnings.append(f"Empty Bronze file: {bronze_path}")
        except Exception as e:
            bronze_warnings.append(f"Cannot read {bronze_path}: {e}")

    if bronze_errors:
        print(f"\n[FAIL] Bronze quality gate FAILED with {len(bronze_errors)} error(s):")
        for err in bronze_errors:
            print(f"  - {err}")
        print("\nSilver transformation BLOCKED. Fix Bronze data and re-run ingestion.")
        import sys
        sys.exit(1)
    elif bronze_warnings:
        print(f"\n[WARN] Bronze quality gate passed with {len(bronze_warnings)} warning(s):")
        for w in bronze_warnings:
            print(f"  - {w}")
    else:
        print("[OK] Bronze quality gate PASSED — all datasets valid")

    # -----------------------------------------------------------------------
    # PROCEED WITH TRANSFORMATIONS
    # -----------------------------------------------------------------------
    SILVER.mkdir(exist_ok=True)
    total_rows = 0

    # Process OHLCV datasets (daily trading data)
    for bronze_rel, name, category in OHLCV_DATASETS:
        bronze_path = BRONZE / bronze_rel
        print(f"\n[SILVER] Processing OHLCV {category}/{name}")
        df = load_bronze(bronze_path)
        if df.empty:
            continue

        df = normalize_ohlcv(df)
        df = compute_derived_ohlcv(df)

        # Add metadata
        df["_asset"] = name
        df["_category"] = category
        df["_processed_at"] = datetime.now(timezone.utc).isoformat()

        save_silver(df, name, category)
        total_rows += len(df)

    # Process scalar datasets (macro/sentiment at native frequency)
    for bronze_rel, name, category, value_col in SCALAR_DATASETS:
        bronze_path = BRONZE / bronze_rel
        print(f"\n[SILVER] Processing SCALAR {category}/{name} (native frequency)")
        df = load_bronze(bronze_path)
        if df.empty:
            continue

        df = normalize_scalar(df, value_col, name)
        df = compute_derived_scalar(df)

        # Add metadata
        df["_asset"] = name
        df["_category"] = category
        df["_frequency"] = "native"
        df["_processed_at"] = datetime.now(timezone.utc).isoformat()

        save_silver(df, name, category)
        total_rows += len(df)

    print("\n" + "=" * 60)
    print(f"TOTAL SILVER ROWS: {total_rows:,}")
    print(f"NOTE: Macro data kept at native frequency (NO forward-fill)")
    print(f"      Use merge_macro_to_daily() for joining macro to daily data")
    print("=" * 60)
