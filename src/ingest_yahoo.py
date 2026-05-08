"""
ingest_yahoo.py
Institutional-grade Yahoo Finance data ingestion for Bronze layer.
Feeds: Equities, Commodities, Risk (VIX, DXY), Treasury Proxies
"""
import os
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------
BRONZE_ROOT = Path("bronze")
START_DATE = "2015-01-01"
END_DATE = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds

TICKERS = {
    # Equities
    "equities": {
        "SPY": "sp500_etf",           # Proxy for S&P 500
        "^IXIC": "nasdaq_composite",   # Nasdaq Composite
        "AAPL": "aapl",
        "NVDA": "nvda",
        "MSFT": "msft",
        "TSLA": "tsla",
        "AMZN": "amzn",
    },
    # Sector ETFs (for Sector Rotation & Momentum)
    "sectors": {
        "XLK": "sector_technology",
        "XLE": "sector_energy",
        "XLF": "sector_financials",
        "XLV": "sector_healthcare",
        "XLI": "sector_industrials",
        "XLP": "sector_consumer_staples",
        "XLY": "sector_consumer_discretionary",
        "XLU": "sector_utilities",
        "XLRE": "sector_real_estate",
        "XLB": "sector_materials",
    },
    # Market Breadth proxies
    "breadth": {
        "IWM": "russell_2000",         # Small-cap vs SPY for breadth
        "QQQ": "nasdaq_100",           # Nasdaq 100 ETF
    },
    # Commodities
    "commodities": {
        "GC=F": "gold_futures",        # Gold futures (proxy for spot)
        "CL=F": "crude_oil_wti",       # WTI Crude Oil futures
        "SI=F": "silver_futures",      # Silver futures
        "NG=F": "natural_gas_futures", # Natural Gas futures
    },
    # Risk / FX
    "risk": {
        "^VIX": "vix",
        "^VIX3M": "vix3m",             # 3-month VIX for term structure
        "DX-Y.NYB": "dxy",             # US Dollar Index proxy
    },
    # Treasury Proxies (Yahoo tickers)
    "macro": {
        "^TNX": "treasury_10y_proxy",  # CBOE 10-Year Treasury Yield
        "^FVX": "treasury_5y_proxy",   # CBOE 5-Year Treasury Yield
        "^IRX": "treasury_13w_proxy",  # CBOE 13-Week Treasury Yield (proxy for Fed Funds)
    },
    # Crypto (Yahoo as primary — longer history than free CoinGecko)
    "crypto": {
        "BTC-USD": "btc_usd",
        "ETH-USD": "eth_usd",
    },
}

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def validate_ohlcv(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Enforce bronze schema and quality checks."""
    if df is None or df.empty:
        raise ValueError(f"Empty dataframe returned for {symbol}")

    # Ensure we have a Date column (index or column)
    if "Date" not in df.columns:
        df = df.reset_index()
        # Rename common index names
        rename_map = {}
        for col in df.columns:
            if str(col).lower() in {"date", "datetime", "timestamp"}:
                rename_map[col] = "Date"
        if rename_map:
            df = df.rename(columns=rename_map)
        else:
            # If first column looks like a date, rename it
            if pd.api.types.is_datetime64_any_dtype(df.iloc[:, 0]):
                df = df.rename(columns={df.columns[0]: "Date"})

    if "Date" not in df.columns:
        raise ValueError(f"Could not locate Date column for {symbol}")

    df["Date"] = pd.to_datetime(df["Date"], utc=True)

    # Standardize column names
    df = df.rename(columns=str.capitalize)
    required = {"Date", "Open", "High", "Low", "Close", "Volume"}
    missing = required - set(df.columns)
    if missing:
        # Try alternative capitalizations
        alt_map = {c.lower(): c for c in df.columns}
        for req in missing:
            if req.lower() in alt_map:
                df = df.rename(columns={alt_map[req.lower()]: req})
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns {missing} for {symbol}")

    # Ensure numeric
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Quality checks
    before = len(df)
    df = df[df["Close"] > 0]
    if len(df) < before:
        print(f"  [WARN] {symbol}: {before - len(df)} rows with non-positive Close dropped")

    before = len(df)
    df = df[df["Volume"] >= 0]
    if len(df) < before:
        print(f"  [WARN] {symbol}: {before - len(df)} rows with negative Volume dropped")

    before = len(df)
    df = df[df["High"] >= df["Low"]]
    if len(df) < before:
        print(f"  [WARN] {symbol}: {before - len(df)} rows with High < Low dropped")

    # Add metadata
    df["_symbol"] = symbol
    df["_source"] = "yahoo_finance"
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    return df


def fetch_with_retry(ticker: str, start: str, end: str, max_retries: int = MAX_RETRIES) -> pd.DataFrame:
    """Download from Yahoo Finance with exponential backoff retry."""
    for attempt in range(max_retries):
        try:
            data = yf.download(
                tickers=ticker,
                start=start,
                end=end,
                progress=False,
                auto_adjust=True,
            )
            return data
        except Exception as e:
            delay = RETRY_DELAY * (2 ** attempt)
            print(f"  [RETRY {attempt+1}/{max_retries}] {ticker} failed: {e}. Waiting {delay}s...")
            time.sleep(delay)
    return pd.DataFrame()


def fetch_and_save(ticker: str, name: str, category: str) -> pd.DataFrame:
    """Download from Yahoo Finance and persist as Parquet with incremental ingestion."""
    out_dir = BRONZE_ROOT / category / name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{name}.parquet"

    print(f"[YAHOO] Fetching {ticker} -> {category}/{name}")

    # Incremental: check existing data to determine start date
    existing_dates = set()
    if out_path.exists():
        try:
            existing_df = pd.read_parquet(out_path)
            if not existing_df.empty and "Date" in existing_df.columns:
                existing_df["Date"] = pd.to_datetime(existing_df["Date"], utc=True)
                existing_dates = set(existing_df["Date"].dt.normalize())
                # Only fetch data after the latest existing date
                latest_date = existing_df["Date"].max()
                incremental_start = (latest_date - timedelta(days=1)).strftime("%Y-%m-%d")
                print(f"  [INFO] Found {len(existing_df)} existing rows. Fetching from {incremental_start}")
            else:
                incremental_start = START_DATE
        except Exception as e:
            print(f"  [WARN] Could not read existing data: {e}. Full fetch.")
            incremental_start = START_DATE
    else:
        incremental_start = START_DATE

    # Fetch with retry
    data = fetch_with_retry(ticker, incremental_start, END_DATE)

    if data.empty:
        print(f"  [WARN] No data returned for {ticker}")
        return pd.DataFrame()

    # yfinance returns MultiIndex columns in recent versions; flatten
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    # Rename Adjusted Close if present
    if "Adj Close" in data.columns:
        data = data.rename(columns={"Adj Close": "Adj_Close"})

    # Drop derived columns that yfinance adds (year, month, etc.)
    # Bronze must store only raw OHLCV + metadata
    derived_cols = {"year", "month", "Dividends", "Stock Splits"}
    drop_cols = derived_cols & set(data.columns)
    if drop_cols:
        data = data.drop(columns=list(drop_cols))

    try:
        data = validate_ohlcv(data, ticker)
    except Exception as e:
        print(f"  [ERROR] Validation failed for {ticker}: {e}")
        return pd.DataFrame()

    # Deduplicate: remove rows with dates already in existing data
    if existing_dates:
        data["date_normalized"] = data["Date"].dt.normalize()
        new_rows = data[~data["date_normalized"].isin(existing_dates)]
        new_rows = new_rows.drop(columns=["date_normalized"])
        if not new_rows.empty:
            # Append new data to existing
            combined = pd.concat([existing_df, new_rows], ignore_index=True)
            combined = combined.drop_duplicates(subset=["Date"], keep="last")
            combined = combined.sort_values("Date").reset_index(drop=True)
            combined.to_parquet(out_path, index=False, engine="pyarrow")
            print(f"  [OK] Incremental: {len(new_rows)} new rows added. Total: {len(combined)} rows -> {out_path}")
            return new_rows
        else:
            print(f"  [OK] No new data for {ticker}. Existing: {len(existing_df)} rows")
            return pd.DataFrame()
    else:
        # First ingestion: save all data
        data.to_parquet(out_path, index=False, engine="pyarrow")
        print(f"  [OK] Saved {len(data)} rows to {out_path}")
        return data


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("BRONZE INGESTION: YAHOO FINANCE")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print("=" * 60)

    total_rows = 0
    for category, mapping in TICKERS.items():
        print(f"\n--- Category: {category.upper()} ---")
        for ticker, name in mapping.items():
            df = fetch_and_save(ticker, name, category)
            total_rows += len(df)

    print("\n" + "=" * 60)
    print(f"TOTAL ROWS INGESTED: {total_rows:,}")
    print("=" * 60)
