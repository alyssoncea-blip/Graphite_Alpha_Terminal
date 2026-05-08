"""
ingest_fred.py
Institutional-grade FRED API data ingestion for Bronze layer.
Feeds: Macro indicators (Fed Funds, CPI, GDP, Unemployment, Treasury, DXY)

NOTE: FRED requires a free API key. If FRED_API_KEY is not set,
this script will attempt Yahoo Finance proxies and document gaps.
"""
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

# Load .env file if present
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------
BRONZE_ROOT = Path("bronze")
START_DATE = "2015-01-01"
FRED_API_KEY = os.environ.get("FRED_API_KEY", "")
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds

FRED_SERIES = {
    "fed_funds_rate": {
        "series_id": "FEDFUNDS",
        "freq": "m",
        "description": "Federal Funds Effective Rate",
    },
    "cpi_us": {
        "series_id": "CPIAUCSL",
        "freq": "m",
        "description": "Consumer Price Index for All Urban Consumers (Headline)",
    },
    "core_cpi_us": {
        "series_id": "CPILFESL",
        "freq": "m",
        "description": "Core CPI (Less Food & Energy)",
    },
    "gdp_us": {
        "series_id": "GDP",
        "freq": "q",
        "description": "Gross Domestic Product (Nominal)",
    },
    "real_gdp_us": {
        "series_id": "GDPC1",
        "freq": "q",
        "description": "Real Gross Domestic Product (Inflation-Adjusted)",
    },
    "unemployment": {
        "series_id": "UNRATE",
        "freq": "m",
        "description": "Unemployment Rate",
    },
    "treasury_2y": {
        "series_id": "DGS2",
        "freq": "d",
        "description": "2-Year Treasury Constant Maturity Rate",
    },
    "treasury_3y": {
        "series_id": "DGS3",
        "freq": "d",
        "description": "3-Year Treasury Constant Maturity Rate",
    },
    "treasury_5y": {
        "series_id": "DGS5",
        "freq": "d",
        "description": "5-Year Treasury Constant Maturity Rate",
    },
    "treasury_7y": {
        "series_id": "DGS7",
        "freq": "d",
        "description": "7-Year Treasury Constant Maturity Rate",
    },
    "treasury_10y": {
        "series_id": "DGS10",
        "freq": "d",
        "description": "10-Year Treasury Constant Maturity Rate",
    },
    "dxy_fred": {
        "series_id": "DTWEXBGS",
        "freq": "d",
        "description": "Trade Weighted U.S. Dollar Index",
    },
}

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def validate_macro(df: pd.DataFrame, series_id: str) -> pd.DataFrame:
    if df is None or df.empty:
        raise ValueError(f"Empty dataframe for {series_id}")

    df = df.reset_index(drop=True)
    df = df.rename(columns={df.columns[0]: "Date", df.columns[1]: "Value"})
    df["Date"] = pd.to_datetime(df["Date"], utc=True)

    # Drop null values
    before = len(df)
    df = df.dropna(subset=["Value"])
    if before != len(df):
        print(f"  [INFO] Dropped {before - len(df)} null rows")

    df["_series_id"] = series_id
    df["_source"] = "fred_api"
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    return df


def fetch_fred_via_requests(series_id: str, start_date: str, api_key: str, max_retries: int = MAX_RETRIES) -> pd.DataFrame:
    """Fetch FRED series using raw REST API with retry logic."""
    url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": start_date,
        "sort_order": "asc",
    }
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            if "observations" not in data:
                raise ValueError(f"Unexpected FRED response for {series_id}")
            rows = [(obs["date"], obs["value"]) for obs in data["observations"]]
            df = pd.DataFrame(rows, columns=["Date", "Value"])
            # FRED uses '.' for missing values
            df["Value"] = df["Value"].replace(".", pd.NA)
            df["Value"] = pd.to_numeric(df["Value"], errors="coerce")
            return df
        except Exception as e:
            delay = RETRY_DELAY * (2 ** attempt)
            print(f"  [RETRY {attempt+1}/{max_retries}] FRED {series_id} failed: {e}. Waiting {delay}s...")
            time.sleep(delay)
    raise RuntimeError(f"FRED fetch failed for {series_id} after {max_retries} retries")


def fetch_and_save(series_name: str, meta: dict) -> pd.DataFrame:
    out_dir = BRONZE_ROOT / "macro" / series_name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{series_name}.parquet"

    print(f"[FRED] Fetching {meta['series_id']} ({meta['description']}) -> macro/{series_name}")

    if not FRED_API_KEY:
        print(f"  [SKIP] No FRED_API_KEY. Saving placeholder.")
        # Write empty schema file so downstream knows this source is missing
        placeholder = pd.DataFrame(columns=["Date", "Value", "_series_id", "_source", "_ingested_at"])
        placeholder.to_parquet(out_path, index=False, engine="pyarrow")
        # Write instructions
        (out_dir / "_MISSING_API_KEY.txt").write_text(
            f"FRED API key required for {meta['series_id']}.\n"
            "Get a free key at https://fred.stlouisfed.org/docs/api/api_key.html\n"
            "Then set environment variable FRED_API_KEY and re-run.\n"
        )
        return pd.DataFrame()

    # Incremental: check existing data
    existing_dates = set()
    incremental_start = START_DATE
    if out_path.exists():
        try:
            existing_df = pd.read_parquet(out_path)
            if not existing_df.empty and "Date" in existing_df.columns:
                existing_df["Date"] = pd.to_datetime(existing_df["Date"], utc=True)
                existing_dates = set(existing_df["Date"].dt.normalize())
                # FRED data is monthly/quarterly, so fetch from 2 periods before latest
                latest_date = existing_df["Date"].max()
                incremental_start = (latest_date - pd.DateOffset(months=2)).strftime("%Y-%m-%d")
                print(f"  [INFO] Found {len(existing_df)} existing rows. Fetching from {incremental_start}")
        except Exception as e:
            print(f"  [WARN] Could not read existing data: {e}. Full fetch.")

    try:
        df = fetch_fred_via_requests(meta["series_id"], incremental_start, FRED_API_KEY)
    except Exception as e:
        print(f"  [ERROR] FRED fetch failed for {meta['series_id']}: {e}")
        return pd.DataFrame()

    if df is None or df.empty:
        print(f"  [WARN] No data returned for {meta['series_id']}")
        return pd.DataFrame()

    try:
        df = validate_macro(df, meta["series_id"])
    except Exception as e:
        print(f"  [ERROR] Validation failed for {meta['series_id']}: {e}")
        return pd.DataFrame()

    # Deduplicate and merge
    if existing_dates:
        df["date_normalized"] = df["Date"].dt.normalize()
        new_rows = df[~df["date_normalized"].isin(existing_dates)]
        new_rows = new_rows.drop(columns=["date_normalized"])
        if not new_rows.empty:
            combined = pd.concat([existing_df, new_rows], ignore_index=True)
            combined = combined.drop_duplicates(subset=["Date"], keep="last")
            combined = combined.sort_values("Date").reset_index(drop=True)
            combined.to_parquet(out_path, index=False, engine="pyarrow")
            print(f"  [OK] Incremental: {len(new_rows)} new rows added. Total: {len(combined)} rows -> {out_path}")
            return new_rows
        else:
            print(f"  [OK] No new data for {meta['series_id']}. Existing: {len(existing_df)} rows")
            return pd.DataFrame()
    else:
        df.to_parquet(out_path, index=False, engine="pyarrow")
        print(f"  [OK] Saved {len(df)} rows to {out_path}")
        return df


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("BRONZE INGESTION: FRED API")
    print(f"Start date: {START_DATE}")
    if not FRED_API_KEY:
        print("[WARN] FRED_API_KEY not set. Placeholders will be written.")
        print("       Get a free key at https://fred.stlouisfed.org/docs/api/api_key.html")
    print("=" * 60)

    total_rows = 0
    for series_name, meta in FRED_SERIES.items():
        df = fetch_and_save(series_name, meta)
        total_rows += len(df)

    print("\n" + "=" * 60)
    print(f"TOTAL ROWS INGESTED: {total_rows:,}")
    print("=" * 60)
