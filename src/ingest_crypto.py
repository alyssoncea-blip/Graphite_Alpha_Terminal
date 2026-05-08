"""
ingest_crypto.py
Institutional-grade crypto data ingestion for Bronze layer.
Feeds: BTC, ETH (CoinGecko + Yahoo fallback), Market Cap, Fear & Greed Index

NOTE: Free CoinGecko API limits historical data to 365 days.
Yahoo Finance is used as primary for price history; CoinGecko for market cap.
"""
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf
from pycoingecko import CoinGeckoAPI

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------
BRONZE_ROOT = Path("bronze")
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def validate_ohlcv(df: pd.DataFrame, symbol: str, source: str) -> pd.DataFrame:
    if df is None or df.empty:
        raise ValueError(f"Empty dataframe for {symbol}")

    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"], utc=True)

    if (df["Close"] <= 0).any():
        bad = df[df["Close"] <= 0].index.tolist()
        print(f"  [WARN] {symbol}: {len(bad)} rows with non-positive Close dropped")
        df = df[df["Close"] > 0]

    df["_symbol"] = symbol
    df["_source"] = source
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    return df


def fetch_yahoo_crypto(ticker: str, name: str) -> pd.DataFrame:
    """Fetch crypto OHLCV from Yahoo Finance as primary source with incremental ingestion."""
    out_dir = BRONZE_ROOT / "crypto" / name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{name}.parquet"

    print(f"[YAHOO-CRYPTO] Fetching {ticker} -> crypto/{name}")

    # Incremental: check existing data
    existing_dates = set()
    incremental_start = "2015-01-01"
    if out_path.exists():
        try:
            existing_df = pd.read_parquet(out_path)
            if not existing_df.empty and "Date" in existing_df.columns:
                existing_df["Date"] = pd.to_datetime(existing_df["Date"], utc=True)
                existing_dates = set(existing_df["Date"].dt.normalize())
                latest_date = existing_df["Date"].max()
                incremental_start = (latest_date - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
                print(f"  [INFO] Found {len(existing_df)} existing rows. Fetching from {incremental_start}")
        except Exception as e:
            print(f"  [WARN] Could not read existing data: {e}. Full fetch.")

    # Fetch with retry
    for attempt in range(MAX_RETRIES):
        try:
            data = yf.download(tickers=ticker, start=incremental_start, progress=False, auto_adjust=True)
            break
        except Exception as e:
            delay = RETRY_DELAY * (2 ** attempt)
            print(f"  [RETRY {attempt+1}/{MAX_RETRIES}] {ticker} failed: {e}. Waiting {delay}s...")
            time.sleep(delay)
    else:
        print(f"  [ERROR] All retries exhausted for {ticker}")
        return pd.DataFrame()

    if data.empty:
        print(f"  [WARN] No data returned for {ticker}")
        return pd.DataFrame()

    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    # Drop derived columns that yfinance adds (year, month, etc.)
    derived_cols = {"year", "month", "Dividends", "Stock Splits"}
    drop_cols = derived_cols & set(data.columns)
    if drop_cols:
        data = data.drop(columns=list(drop_cols))

    data = data.reset_index()
    data = data.rename(columns={
        "Date": "Date",
        "Open": "Open",
        "High": "High",
        "Low": "Low",
        "Close": "Close",
        "Volume": "Volume",
    })
    data["Date"] = pd.to_datetime(data["Date"], utc=True)
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data = data[data["Close"] > 0]
    data["_symbol"] = ticker
    data["_source"] = "yahoo_finance"
    data["_ingested_at"] = datetime.now(timezone.utc).isoformat()

    # Deduplicate and merge
    if existing_dates:
        data["date_normalized"] = data["Date"].dt.normalize()
        new_rows = data[~data["date_normalized"].isin(existing_dates)]
        new_rows = new_rows.drop(columns=["date_normalized"])
        if not new_rows.empty:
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
        data.to_parquet(out_path, index=False, engine="pyarrow")
        print(f"  [OK] Saved {len(data)} rows to {out_path}")
        return data


def fetch_coingecko_market_chart(coin_id: str, name: str, vs_currency: str = "usd") -> pd.DataFrame:
    """Fetch daily prices + market cap from CoinGecko (365-day limit on free tier)."""
    out_dir = BRONZE_ROOT / "crypto" / name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{name}_coingecko.parquet"

    print(f"[COINGECKO] Fetching {coin_id.upper()} market chart (365d) -> crypto/{name}_coingecko")
    cg = CoinGeckoAPI()

    for attempt in range(MAX_RETRIES):
        try:
            data = cg.get_coin_market_chart_by_id(id=coin_id, vs_currency=vs_currency, days=365)
            break
        except Exception as e:
            delay = RETRY_DELAY * (2 ** attempt)
            print(f"  [RETRY {attempt+1}/{MAX_RETRIES}] CoinGecko {coin_id} failed: {e}. Waiting {delay}s...")
            time.sleep(delay)
    else:
        print(f"  [ERROR] All retries exhausted for CoinGecko {coin_id}")
        return pd.DataFrame()

    if not data or "prices" not in data:
        print(f"  [WARN] No market chart data returned for {coin_id}")
        return pd.DataFrame()

    prices = pd.DataFrame(data["prices"], columns=["timestamp", "Close"])
    prices["Date"] = pd.to_datetime(prices["timestamp"], unit="ms", utc=True)
    prices = prices.drop(columns=["timestamp"])

    if "market_caps" in data:
        caps = pd.DataFrame(data["market_caps"], columns=["timestamp", "market_cap"])
        caps["Date"] = pd.to_datetime(caps["timestamp"], unit="ms", utc=True)
        caps = caps.drop(columns=["timestamp"])
        prices = prices.merge(caps, on="Date", how="left")

    if "total_volumes" in data:
        vols = pd.DataFrame(data["total_volumes"], columns=["timestamp", "volume"])
        vols["Date"] = pd.to_datetime(vols["timestamp"], unit="ms", utc=True)
        vols = vols.drop(columns=["timestamp"])
        prices = prices.merge(vols, on="Date", how="left")

    # Resample to daily
    prices = prices.set_index("Date").resample("D").last().reset_index()
    prices = prices.dropna(subset=["Close"])

    prices["Open"] = prices["Close"]
    prices["High"] = prices["Close"]
    prices["Low"] = prices["Close"]
    prices["Volume"] = prices.get("volume", pd.NA)

    df = prices[["Date", "Open", "High", "Low", "Close", "Volume", "market_cap"]]
    df = validate_ohlcv(df, coin_id, "coingecko")

    df.to_parquet(out_path, index=False, engine="pyarrow")
    print(f"  [OK] Saved {len(df)} rows to {out_path}")
    return df


def fetch_total_market_cap() -> pd.DataFrame:
    """Fetch global crypto market cap via CoinGecko /global (current only) 
    and build a lightweight history from BTC+ETH dominance proxy."""
    out_dir = BRONZE_ROOT / "crypto" / "crypto_market_cap"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "crypto_market_cap.parquet"

    print(f"[COINGECKO] Fetching total market cap snapshot -> crypto/crypto_market_cap")
    cg = CoinGeckoAPI()
    try:
        global_data = cg.get_global()
    except Exception as e:
        print(f"  [ERROR] CoinGecko global snapshot failed: {e}")
        global_data = {}

    total_cap = None
    if global_data and "data" in global_data:
        total_cap = global_data["data"].get("total_market_cap", {}).get("usd")

    # Build a minimal daily history: read BTC+ETH market cap from CoinGecko files
    # and infer total cap = BTC_cap / BTC_dominance
    btc_path = BRONZE_ROOT / "crypto" / "btc_usd" / "btc_usd_coingecko.parquet"
    if btc_path.exists() and total_cap:
        btc_df = pd.read_parquet(btc_path)
        if "market_cap" in btc_df.columns and not btc_df["market_cap"].isna().all():
            # Use latest BTC dominance from global snapshot
            btc_dominance = global_data["data"].get("market_cap_percentage", {}).get("btc", 50)
            btc_df["total_market_cap"] = btc_df["market_cap"] / (btc_dominance / 100)
            df = btc_df[["Date", "total_market_cap"]].copy()
            df["_source"] = "coingecko_derived"
            df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
            df.to_parquet(out_path, index=False, engine="pyarrow")
            print(f"  [OK] Saved {len(df)} derived rows to {out_path}")
            return df

    print(f"  [WARN] Could not build market cap history")
    return pd.DataFrame()


def fetch_fear_greed() -> pd.DataFrame:
    """Fetch Fear & Greed Index from alternative.me."""
    out_dir = BRONZE_ROOT / "crypto" / "fear_greed_index"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "fear_greed_index.parquet"

    print(f"[ALTERNATIVE.ME] Fetching Fear & Greed Index -> crypto/fear_greed_index")
    url = "https://api.alternative.me/fng/?limit=0"
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"  [ERROR] Fear & Greed API failed: {e}")
        return pd.DataFrame()

    payload = resp.json()
    if "data" not in payload:
        print(f"  [WARN] Unexpected Fear & Greed response format")
        return pd.DataFrame()

    df = pd.DataFrame(payload["data"])
    df = df.rename(columns={
        "timestamp": "Date",
        "value": "score",
        "value_classification": "classification",
    })
    df["Date"] = pd.to_numeric(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])
    df["Date"] = pd.to_datetime(df["Date"], unit="s", utc=True)
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df = df[["Date", "score", "classification"]]
    df = df.dropna(subset=["score"])

    df["_source"] = "alternative_me"
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()

    df.to_parquet(out_path, index=False, engine="pyarrow")
    print(f"  [OK] Saved {len(df)} rows to {out_path}")
    return df


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("BRONZE INGESTION: CRYPTO & FEAR & GREED")
    print("=" * 60)

    total_rows = 0

    # Primary: Yahoo Finance (unlimited history)
    df_btc_yh = fetch_yahoo_crypto("BTC-USD", "btc_usd")
    total_rows += len(df_btc_yh)

    df_eth_yh = fetch_yahoo_crypto("ETH-USD", "eth_usd")
    total_rows += len(df_eth_yh)

    # Supplemental: CoinGecko 365-day market cap
    df_btc_cg = fetch_coingecko_market_chart("bitcoin", "btc_usd")
    total_rows += len(df_btc_cg)

    df_eth_cg = fetch_coingecko_market_chart("ethereum", "eth_usd")
    total_rows += len(df_eth_cg)

    # Derived market cap
    df_cap = fetch_total_market_cap()
    total_rows += len(df_cap)

    # Sentiment
    df_fg = fetch_fear_greed()
    total_rows += len(df_fg)

    print("\n" + "=" * 60)
    print(f"TOTAL ROWS INGESTED: {total_rows:,}")
    print("=" * 60)
