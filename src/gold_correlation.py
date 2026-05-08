"""
gold_correlation.py
Institutional-grade Gold layer: rolling cross-asset correlation matrix.
"""
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

SILVER = Path("silver")
GOLD = Path("gold")

ASSETS = {
    "SP500": ("sp500.parquet", "equities"),
    "Nasdaq": ("nasdaq.parquet", "equities"),
    "BTC": ("btc.parquet", "crypto"),
    "ETH": ("eth.parquet", "crypto"),
    "Gold": ("gold.parquet", "commodities"),
    "Oil": ("oil.parquet", "commodities"),
    "DXY": ("dxy.parquet", "risk"),
    "VIX": ("vix.parquet", "risk"),
    "Treasury10Y": ("treasury_10y.parquet", "macro"),
}

WINDOWS = {
    "30d": 30,
    "90d": 90,
    "252d": 252,
}


def load_log_returns(name: str, category: str) -> pd.Series:
    path = SILVER / category / f"{name}"
    df = pd.read_parquet(path)
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    df = df.sort_values("Date").set_index("Date")
    return df["log_return"]


if __name__ == "__main__":
    print("=" * 60)
    print("GOLD LAYER: CROSS-ASSET CORRELATION")
    print("=" * 60)

    # Load all returns
    returns = {}
    missing = []
    for asset, (name, cat) in ASSETS.items():
        try:
            returns[asset] = load_log_returns(name, cat)
            print(f"[LOAD] {asset}: {len(returns[asset])} days")
        except FileNotFoundError:
            missing.append(asset)
            print(f"[SKIP] {asset}: silver file not found ({cat}/{name})")
        except Exception as e:
            missing.append(asset)
            print(f"[ERROR] {asset}: {e}")

    if len(returns) < 3:
        print(f"\n[FAIL] Only {len(returns)} assets loaded (need >= 3). Aborting.")
        import sys
        sys.exit(1)

    if missing:
        print(f"\n[WARN] Skipped {len(missing)} assets: {', '.join(missing)}")

    # Build aligned DataFrame — use pairwise complete observations
    df_returns = pd.DataFrame(returns).dropna(how="all")
    # Do NOT fillna(0) — it artificially pulls correlations toward zero
    # Instead, use pairwise complete observations in rolling correlation
    print(f"[ALIGN] Common dates: {len(df_returns)} days")

    records = []
    for window_name, window in WINDOWS.items():
        print(f"\n[COMPUTE] Rolling {window_name} correlations ...")
        # Use pairwise=True with min_periods to handle missing data properly
        rolling_corr = df_returns.rolling(window=window, min_periods=window // 2).corr(pairwise=True)

        # rolling_corr is a MultiIndex: (Date, Asset)
        for date in rolling_corr.index.get_level_values(0).unique():
            if pd.isna(date):
                continue
            corr_matrix = rolling_corr.loc[date]
            for asset_a in ASSETS.keys():
                for asset_b in ASSETS.keys():
                    if asset_a == asset_b:
                        continue
                    val = corr_matrix.loc[asset_a, asset_b]
                    if pd.isna(val):
                        continue
                    records.append({
                        "date": date,
                        "asset_a": asset_a,
                        "asset_b": asset_b,
                        "window": window_name,
                        "correlation": round(val, 4),
                    })

    df_corr = pd.DataFrame(records)
    out_path = GOLD / "cross_asset_correlation.parquet"
    df_corr.to_parquet(out_path, index=False, engine="pyarrow")
    print(f"\n[OK] Saved {len(df_corr)} correlation records to {out_path}")
    print("=" * 60)
