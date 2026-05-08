"""
gold_regime.py
Institutional-grade Gold layer: macro regime classification.
Rule-based regimes: Expansion, Slowdown, Stagflation, Recession, Recovery.

Updated to work with native-frequency macro data (no forward-fill).
Uses merge_asof to join macro indicators to a daily calendar.
"""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

SILVER = Path("silver")
GOLD = Path("gold")


def load_series(name: str, category: str) -> pd.Series:
    df = pd.read_parquet(SILVER / category / f"{name}.parquet")
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    df = df.sort_values("Date").set_index("Date")
    return df["Close"]


def load_series_df(name: str, category: str) -> pd.DataFrame:
    """Load full DataFrame for merge_asof operations."""
    df = pd.read_parquet(SILVER / category / f"{name}.parquet")
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    return df.sort_values("Date")


def classify_regime(row: pd.Series) -> str:
    """Rule-based macro regime classification."""
    gdp = row.get("gdp", np.nan)
    unemp = row.get("unemployment", np.nan)
    cpi = row.get("cpi", np.nan)
    fed = row.get("fed_funds", np.nan)
    t10 = row.get("treasury_10y", np.nan)
    t2 = row.get("treasury_2y", np.nan)

    # Yield curve inversion (proxy)
    inverted = (t10 - t2) < 0 if pd.notna(t10) and pd.notna(t2) else False

    # Recession: GDP negative, unemployment rising, inverted yield curve
    if pd.notna(gdp) and gdp < 0 and pd.notna(unemp) and unemp > 5 and inverted:
        return "Recession"

    # Stagflation: GDP negative, inflation high, unemployment rising
    if pd.notna(gdp) and gdp < 0 and pd.notna(cpi) and cpi > 4 and pd.notna(unemp) and unemp > 5:
        return "Stagflation"

    # Expansion: GDP > 2%, unemployment falling/stable, inflation stable
    if pd.notna(gdp) and gdp > 2 and pd.notna(unemp) and unemp < 6 and pd.notna(cpi) and cpi < 4:
        return "Expansion"

    # Slowdown: GDP 0-2%, unemployment flat/rising
    if pd.notna(gdp) and 0 <= gdp <= 2:
        return "Slowdown"

    # Recovery: GDP > 0 after trough (simplified: GDP positive but unemployment still elevated)
    if pd.notna(gdp) and gdp > 0 and pd.notna(unemp) and unemp >= 5:
        return "Recovery"

    # Fallback
    if pd.notna(gdp) and gdp > 0:
        return "Expansion"
    return "Transitional"


def classify_inflation(cpi: float) -> str:
    if pd.isna(cpi):
        return "Unknown"
    if cpi < 2:
        return "Low"
    if cpi < 4:
        return "Moderate"
    if cpi < 6:
        return "High"
    return "Extreme"


def classify_liquidity(fed: float) -> str:
    if pd.isna(fed):
        return "Unknown"
    if fed < 2:
        return "Loose"
    if fed < 4:
        return "Neutral"
    return "Tight"


def classify_risk(vix: float, dxy_slope: float, nasdaq_slope: float) -> str:
    if pd.isna(vix):
        return "Unknown"
    score = 0
    if vix < 20:
        score += 1
    elif vix > 30:
        score -= 1
    if pd.notna(dxy_slope) and dxy_slope < 0:
        score += 1
    elif pd.notna(dxy_slope) and dxy_slope > 0:
        score -= 1
    if pd.notna(nasdaq_slope) and nasdaq_slope > 0:
        score += 1
    elif pd.notna(nasdaq_slope) and nasdaq_slope < 0:
        score -= 1

    if score >= 2:
        return "Risk-On"
    if score <= -2:
        return "Risk-Off"
    if abs(score) <= 1:
        return "Transitional"
    return "Neutral"


if __name__ == "__main__":
    print("=" * 60)
    print("GOLD LAYER: MACRO REGIME")
    print("=" * 60)

    # Load macro series at native frequency with error handling
    macro_loaders = [
        ("cpi", "cpi", "macro"),
        ("fed_funds", "fed_funds", "macro"),
        ("unemployment", "unemployment", "macro"),
        ("gdp", "gdp", "macro"),
        ("treasury_10y", "treasury_10y", "macro"),
        ("treasury_2y", "treasury_2y", "macro"),
    ]

    macro_dfs = {}
    missing_macro = []
    for var, name, cat in macro_loaders:
        try:
            macro_dfs[var] = load_series_df(name, cat)
        except FileNotFoundError:
            missing_macro.append(var)
            print(f"[SKIP] {var}: silver file not found ({cat}/{name})")
        except Exception as e:
            missing_macro.append(var)
            print(f"[ERROR] {var}: {e}")

    if len(macro_dfs) < 4:
        print(f"\n[FAIL] Only {len(macro_dfs)} macro series loaded (need >= 4). Aborting.")
        import sys
        sys.exit(1)

    if missing_macro:
        print(f"\n[WARN] Missing {len(missing_macro)} macro series: {', '.join(missing_macro)}")

    # Load risk/market series (daily)
    risk_loaders = [
        ("vix", "vix", "risk"),
        ("dxy", "dxy", "risk"),
        ("nasdaq", "nasdaq", "equities"),
    ]

    risk_series = {}
    missing_risk = []
    for var, name, cat in risk_loaders:
        try:
            risk_series[var] = load_series(name, cat)
        except FileNotFoundError:
            missing_risk.append(var)
            print(f"[SKIP] {var}: silver file not found ({cat}/{name})")
        except Exception as e:
            missing_risk.append(var)
            print(f"[ERROR] {var}: {e}")

    if "vix" not in risk_series:
        print("\n[FAIL] VIX is required for regime classification. Aborting.")
        import sys
        sys.exit(1)

    if missing_risk:
        print(f"\n[WARN] Missing {len(missing_risk)} risk series: {', '.join(missing_risk)}")

    # Create a daily calendar from the daily series
    daily_calendar = pd.DataFrame({"Date": risk_series["vix"].index}).sort_values("Date")
    daily_calendar["vix"] = risk_series["vix"].values
    if "dxy" in risk_series:
        daily_calendar["dxy"] = risk_series["dxy"].reindex(risk_series["vix"].index).values
    if "nasdaq" in risk_series:
        daily_calendar["nasdaq"] = risk_series["nasdaq"].reindex(risk_series["vix"].index).values

    # Compute slopes (20-day MA change)
    if "dxy" in daily_calendar.columns:
        daily_calendar["dxy_slope"] = daily_calendar["dxy"].rolling(20).mean().diff()
    else:
        daily_calendar["dxy_slope"] = np.nan
    if "nasdaq" in daily_calendar.columns:
        daily_calendar["nasdaq_slope"] = daily_calendar["nasdaq"].rolling(20).mean().diff()
    else:
        daily_calendar["nasdaq_slope"] = np.nan

    # Merge macro data to daily calendar using merge_asof
    for var_name, df in macro_dfs.items():
        macro_col = df[["Date", "Close"]].rename(columns={"Close": var_name}).sort_values("Date")
        daily_calendar = pd.merge_asof(
            daily_calendar.sort_values("Date"),
            macro_col,
            on="Date",
            direction="backward"
        )

    # Classify regimes
    daily_calendar["regime"] = daily_calendar.apply(classify_regime, axis=1)
    daily_calendar["inflation_regime"] = daily_calendar.get("cpi", pd.Series(np.nan, index=daily_calendar.index)).apply(classify_inflation)
    daily_calendar["liquidity_regime"] = daily_calendar.get("fed_funds", pd.Series(np.nan, index=daily_calendar.index)).apply(classify_liquidity)
    daily_calendar["risk_regime"] = daily_calendar.apply(
        lambda row: classify_risk(row["vix"], row.get("dxy_slope", np.nan), row.get("nasdaq_slope", np.nan)), axis=1
    )

    # Output
    out = daily_calendar[[
        "Date", "regime", "inflation_regime", "liquidity_regime", "risk_regime"
    ]].copy()
    out["_processed_at"] = datetime.now(timezone.utc).isoformat()

    out_path = GOLD / "macro_regime.parquet"
    out.to_parquet(out_path, index=False, engine="pyarrow")
    print(f"[OK] Saved {len(out)} regime records to {out_path}")
    print(out.tail(10).to_string(index=False))
    print("=" * 60)
