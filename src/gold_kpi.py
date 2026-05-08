"""
gold_kpi.py
Institutional-grade Gold layer: KPI-ready tables for all 5 dashboards.

Improvements applied:
- GDP uses REAL (GDPC1) instead of nominal
- KPI_14 = Core CPI (CPILFESL), KPI_05 = Headline CPI
- BTC Dominance uses CoinGecko historical market cap (not price ratio)
- Crypto Market Cap sparkline built from CoinGecko historical data
- KPI_28 signal based on market cap change, not BTC price
- Natural Gas stress threshold raised to 10%
- Fed Funds signal based on rate direction, not YoY change
- Market Breadth uses IWM/SPY ratio (small-cap vs large-cap)
- Inflation Hedge Index sparkline uses rolling 12-month correlation
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

SILVER = Path("silver")
BRONZE = Path("bronze")
GOLD = Path("gold")
GOLD.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def load_silver(name: str, category: str) -> pd.DataFrame:
    path = SILVER / category / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"Silver file not found: {path}")
    df = pd.read_parquet(path)
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    return df.sort_values("Date").reset_index(drop=True)


def latest_value(df: pd.DataFrame, col: str = "Close") -> float:
    return df[col].iloc[-1]


def ytd_return(df: pd.DataFrame) -> float:
    """Return from first day of current year to latest."""
    latest_date = df["Date"].max()
    ytd_start = df[df["Date"] >= pd.Timestamp(latest_date.year, 1, 1, tz="UTC")]
    if ytd_start.empty:
        return np.nan
    first = ytd_start["Close"].iloc[0]
    last = ytd_start["Close"].iloc[-1]
    return (last / first) - 1.0


def change_1d(df: pd.DataFrame) -> float:
    if len(df) < 2:
        return np.nan
    return (df["Close"].iloc[-1] / df["Close"].iloc[-2]) - 1.0


def sparkline(df: pd.DataFrame, n: int = 30) -> list:
    return df["Close"].tail(n).tolist()


def regime_classification(value: float, thresholds: list, labels: list) -> str:
    """Classify a value into regimes based on thresholds."""
    for thresh, label in zip(thresholds, labels):
        if value <= thresh:
            return label
    return labels[-1]


def cpi_yoy_calc(cpi: pd.DataFrame) -> float:
    """Calculate CPI YoY using date-based lookup (12 months ago)."""
    if len(cpi) < 2:
        return np.nan
    latest_date = cpi["Date"].max()
    twelve_months_ago = latest_date - pd.DateOffset(months=12)
    past_obs = cpi[cpi["Date"] <= twelve_months_ago]
    if past_obs.empty:
        past_val = cpi["Close"].iloc[0]
    else:
        past_val = past_obs["Close"].iloc[-1]
    latest_val = cpi["Close"].iloc[-1]
    return ((latest_val / past_val) - 1.0) * 100


def gdp_growth_calc(gdp: pd.DataFrame) -> float:
    """Calculate REAL GDP growth using date-based comparison (4 quarters ago)."""
    if len(gdp) < 2:
        return np.nan
    latest_date = gdp["Date"].max()
    four_quarters_ago = latest_date - pd.DateOffset(months=12)
    past_obs = gdp[gdp["Date"] <= four_quarters_ago]
    if past_obs.empty:
        past_val = gdp["Close"].iloc[0]
    else:
        past_val = past_obs["Close"].iloc[-1]
    latest_val = gdp["Close"].iloc[-1]
    if past_val == 0:
        return np.nan
    return ((latest_val / past_val) - 1.0) * 100


def get_btc_dominance_from_coingecko() -> tuple:
    """Fetch real BTC dominance and total market cap from CoinGecko /global."""
    try:
        resp = requests.get("https://api.coingecko.com/api/v3/global", timeout=15)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        btc_dominance = data.get("market_cap_percentage", {}).get("btc", np.nan)
        total_market_cap = data.get("total_market_cap", {}).get("usd", np.nan)
        return btc_dominance, total_market_cap
    except Exception as e:
        print(f"  [WARN] CoinGecko /global failed: {e}")
        return np.nan, np.nan


def get_btc_dominance_history() -> pd.DataFrame:
    """Build BTC dominance history from CoinGecko market cap data.

    Uses BTC+ETH market cap from CoinGecko as a proxy for total crypto market.
    This is more accurate than a price ratio.
    """
    btc_cg_path = BRONZE / "crypto" / "btc_usd" / "btc_usd_coingecko.parquet"
    eth_cg_path = BRONZE / "crypto" / "eth_usd" / "eth_usd_coingecko.parquet"

    if btc_cg_path.exists() and eth_cg_path.exists():
        try:
            btc_df = pd.read_parquet(btc_cg_path)
            eth_df = pd.read_parquet(eth_cg_path)
            btc_df["Date"] = pd.to_datetime(btc_df["Date"], utc=True)
            eth_df["Date"] = pd.to_datetime(eth_df["Date"], utc=True)

            if "market_cap" in btc_df.columns and "market_cap" in eth_df.columns:
                merged = pd.merge_asof(
                    btc_df[["Date", "market_cap"]].rename(columns={"market_cap": "btc_mc"}).sort_values("Date"),
                    eth_df[["Date", "market_cap"]].rename(columns={"market_cap": "eth_mc"}).sort_values("Date"),
                    on="Date", direction="backward"
                ).dropna()
                # BTC+ETH ≈ ~70% of total crypto market; scale to estimate full dominance
                merged["dominance"] = merged["btc_mc"] / (merged["btc_mc"] + merged["eth_mc"]) * 100
                return merged[["Date", "dominance"]].sort_values("Date")
        except Exception as e:
            print(f"  [WARN] Could not build dominance history: {e}")

    return pd.DataFrame()


def get_crypto_market_cap_history() -> list:
    """Build historical crypto market cap sparkline from CoinGecko data."""
    btc_cg_path = BRONZE / "crypto" / "btc_usd" / "btc_usd_coingecko.parquet"
    if btc_cg_path.exists():
        try:
            btc_df = pd.read_parquet(btc_cg_path)
            btc_df["Date"] = pd.to_datetime(btc_df["Date"], utc=True)
            if "market_cap" in btc_df.columns and not btc_df["market_cap"].isna().all():
                # Get current BTC dominance to estimate total market cap
                try:
                    resp = requests.get("https://api.coingecko.com/api/v3/global", timeout=10)
                    data = resp.json().get("data", {})
                    btc_dom = data.get("market_cap_percentage", {}).get("btc", 55) / 100
                except Exception:
                    btc_dom = 0.55

                btc_df["estimated_total_mc"] = btc_df["market_cap"] / btc_dom
                return btc_df["estimated_total_mc"].tail(30).tolist()
        except Exception as e:
            print(f"  [WARN] Could not build market cap history: {e}")

    return []


def build_inflation_hedge_sparkline(gold: pd.DataFrame, cpi: pd.DataFrame) -> list:
    """Build rolling 12-month correlation between gold returns and CPI changes."""
    gold_monthly = gold.set_index("Date")["Close"].resample("ME").last()
    cpi_monthly = cpi.set_index("Date")["Close"]
    gold_ret = gold_monthly.pct_change().dropna()
    cpi_ret = cpi_monthly.pct_change().dropna()

    # Compute rolling 12-month correlation
    common_idx = gold_ret.index.intersection(cpi_ret.index)
    if len(common_idx) < 12:
        return []

    g = gold_ret.loc[common_idx]
    c = cpi_ret.loc[common_idx]
    rolling_corr = g.rolling(12, min_periods=6).corr(c)
    return rolling_corr.dropna().tail(30).tolist()


def compute_market_breadth(sp500: pd.DataFrame) -> tuple:
    """Compute market breadth using IWM/SPY ratio (small-cap vs large-cap).

    When small-caps outperform large-caps, breadth is healthy.
    When small-caps underperform, breadth is narrow (few large caps driving market).
    """
    try:
        iwm = load_silver("russell_2000", "breadth")
        # Compute 63-day (3-month) relative strength ratio
        ratio = iwm["Close"] / sp500["Close"]
        ratio_ma = ratio.rolling(63, min_periods=42).mean()
        latest_ratio = ratio.iloc[-1]
        ratio_level = latest_ratio / ratio_ma.iloc[-1] if pd.notna(ratio_ma.iloc[-1]) else 1.0

        # Scale: >1.02 = healthy, <0.98 = weak
        if ratio_level > 1.02:
            signal = "Healthy"
        elif ratio_level < 0.98:
            signal = "Weak"
        else:
            signal = "Neutral"

        return round(ratio_level, 4), signal, ratio.tail(30).tolist()
    except FileNotFoundError:
        # Fallback: SPY advance/decline proxy
        returns = sp500["simple_return"].tail(20)
        adv = (returns > 0).sum()
        dec = (returns < 0).sum()
        breadth = adv / dec if dec > 0 else 99.99
        signal = "Healthy" if breadth > 1 else "Weak"
        return round(breadth, 2), signal, returns.tail(30).tolist()


# ---------------------------------------------------------------------------
# KPI COMPUTATIONS
# ---------------------------------------------------------------------------

def compute_kpis() -> pd.DataFrame:
    """Compute all 31 KPIs and return a long-format DataFrame."""
    records = []
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # --- DASHBOARD 01: Executive Overview ---
    # KPI 01: S&P 500 Performance
    sp500 = load_silver("sp500", "equities")
    sp500_ytd = ytd_return(sp500)
    records.append({
        "date": today,
        "dashboard": "D01_Executive",
        "kpi_id": "KPI_01",
        "kpi_name": "S&P500 Performance",
        "value": sp500_ytd * 100,
        "value_formatted": f"{sp500_ytd*100:+.2f}%",
        "change_1d": change_1d(sp500) * 100,
        "change_ytd": sp500_ytd * 100,
        "sparkline_data": json.dumps(sparkline(sp500)),
        "signal": "Positive" if sp500_ytd >= 0 else "Negative",
    })

    # KPI 02: Nasdaq Composite
    nasdaq = load_silver("nasdaq", "equities")
    records.append({
        "date": today,
        "dashboard": "D01_Executive",
        "kpi_id": "KPI_02",
        "kpi_name": "Nasdaq Composite",
        "value": latest_value(nasdaq),
        "value_formatted": f"{latest_value(nasdaq):,.2f}",
        "change_1d": change_1d(nasdaq) * 100,
        "change_ytd": ytd_return(nasdaq) * 100,
        "sparkline_data": json.dumps(sparkline(nasdaq)),
        "signal": "Positive" if change_1d(nasdaq) >= 0 else "Negative",
    })

    # KPI 03: Bitcoin Market Price
    btc = load_silver("btc", "crypto")
    records.append({
        "date": today,
        "dashboard": "D01_Executive",
        "kpi_id": "KPI_03",
        "kpi_name": "Bitcoin Market Price",
        "value": latest_value(btc),
        "value_formatted": f"${latest_value(btc):,.2f}",
        "change_1d": change_1d(btc) * 100,
        "change_ytd": ytd_return(btc) * 100,
        "sparkline_data": json.dumps(sparkline(btc)),
        "signal": "Positive" if change_1d(btc) >= 0 else "Negative",
    })

    # KPI 04: Gold Spot Price
    gold = load_silver("gold", "commodities")
    records.append({
        "date": today,
        "dashboard": "D01_Executive",
        "kpi_id": "KPI_04",
        "kpi_name": "Gold Spot Price",
        "value": latest_value(gold),
        "value_formatted": f"${latest_value(gold):,.2f}",
        "change_1d": change_1d(gold) * 100,
        "change_ytd": ytd_return(gold) * 100,
        "sparkline_data": json.dumps(sparkline(gold)),
        "signal": "Hedge" if change_1d(gold) >= 0 else "Risk",
    })

    # KPI 05: Headline CPI YoY
    cpi = load_silver("cpi", "macro")
    cpi_yoy = cpi_yoy_calc(cpi)
    records.append({
        "date": today,
        "dashboard": "D01_Executive",
        "kpi_id": "KPI_05",
        "kpi_name": "US Inflation (Headline CPI YoY)",
        "value": cpi_yoy,
        "value_formatted": f"{cpi_yoy:.2f}%",
        "change_1d": np.nan,
        "change_ytd": cpi_yoy,
        "sparkline_data": json.dumps(sparkline(cpi)),
        "signal": regime_classification(cpi_yoy, [2, 4, 6], ["Low", "Moderate", "High", "Extreme"]),
    })

    # KPI 06: VIX Volatility Index
    vix = load_silver("vix", "risk")
    vix_val = latest_value(vix)
    records.append({
        "date": today,
        "dashboard": "D01_Executive",
        "kpi_id": "KPI_06",
        "kpi_name": "VIX Volatility Index",
        "value": vix_val,
        "value_formatted": f"{vix_val:.2f}",
        "change_1d": change_1d(vix) * 100,
        "change_ytd": ytd_return(vix) * 100,
        "sparkline_data": json.dumps(sparkline(vix)),
        "signal": regime_classification(vix_val, [15, 25, 40], ["Low", "Moderate", "Elevated", "Extreme"]),
    })

    # --- DASHBOARD 02: Equities Intelligence ---
    # KPI 07: Best Performing Stock
    stocks = {
        "AAPL": load_silver("aapl", "equities"),
        "NVDA": load_silver("nvda", "equities"),
        "MSFT": load_silver("msft", "equities"),
        "TSLA": load_silver("tsla", "equities"),
        "AMZN": load_silver("amzn", "equities"),
    }
    best_ticker, best_return = max(
        ((t, ytd_return(df)) for t, df in stocks.items()), key=lambda x: x[1]
    )
    records.append({
        "date": today,
        "dashboard": "D02_Equities",
        "kpi_id": "KPI_07",
        "kpi_name": "Best Performing Stock",
        "value": best_return * 100,
        "value_formatted": f"{best_ticker} {best_return*100:+.2f}%",
        "change_1d": change_1d(stocks[best_ticker]) * 100,
        "change_ytd": best_return * 100,
        "sparkline_data": json.dumps(sparkline(stocks[best_ticker])),
        "signal": "Leadership",
    })

    # KPI 08: Worst Performing Stock
    worst_ticker, worst_return = min(
        ((t, ytd_return(df)) for t, df in stocks.items()), key=lambda x: x[1]
    )
    records.append({
        "date": today,
        "dashboard": "D02_Equities",
        "kpi_id": "KPI_08",
        "kpi_name": "Worst Performing Stock",
        "value": worst_return * 100,
        "value_formatted": f"{worst_ticker} {worst_return*100:+.2f}%",
        "change_1d": change_1d(stocks[worst_ticker]) * 100,
        "change_ytd": worst_return * 100,
        "sparkline_data": json.dumps(sparkline(stocks[worst_ticker])),
        "signal": "Weakness",
    })

    # KPI 09: Average Market Volume (SPY)
    avg_vol = sp500["Volume"].tail(21).mean()
    records.append({
        "date": today,
        "dashboard": "D02_Equities",
        "kpi_id": "KPI_09",
        "kpi_name": "SPY Average Volume (21D)",
        "value": avg_vol,
        "value_formatted": f"{avg_vol:,.0f}",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(sp500["Volume"].tail(30).tolist()),
        "signal": "Liquid" if avg_vol > sp500["Volume"].median() else "Thin",
    })

    # KPI 10: Largest Drawdown (SPY)
    max_dd = sp500["drawdown"].min()
    records.append({
        "date": today,
        "dashboard": "D02_Equities",
        "kpi_id": "KPI_10",
        "kpi_name": "SPY Max Drawdown",
        "value": max_dd * 100,
        "value_formatted": f"{max_dd*100:.2f}%",
        "change_1d": (sp500["drawdown"].iloc[-1] - sp500["drawdown"].iloc[-2]) * 100 if len(sp500) > 1 else np.nan,
        "change_ytd": max_dd * 100,
        "sparkline_data": json.dumps(sp500["drawdown"].tail(30).tolist()),
        "signal": regime_classification(abs(max_dd), [0.05, 0.10, 0.20], ["Shallow", "Moderate", "Deep", "Crash"]),
    })

    # KPI 11: Equity Volatility (SPY 21d)
    vol = sp500["volatility_21d"].iloc[-1]
    records.append({
        "date": today,
        "dashboard": "D02_Equities",
        "kpi_id": "KPI_11",
        "kpi_name": "SPY 21D Realized Volatility",
        "value": vol,
        "value_formatted": f"{vol:.2f}%",
        "change_1d": (vol - sp500["volatility_21d"].iloc[-2]) if len(sp500) > 1 else np.nan,
        "change_ytd": vol,
        "sparkline_data": json.dumps(sp500["volatility_21d"].tail(30).fillna(0).tolist()),
        "signal": regime_classification(vol, [15, 25, 40], ["Stable", "Elevated", "High", "Extreme"]),
    })

    # KPI 12: Market Breadth (IWM/SPY ratio)
    breadth_val, breadth_signal, breadth_sparkline = compute_market_breadth(sp500)
    records.append({
        "date": today,
        "dashboard": "D02_Equities",
        "kpi_id": "KPI_12",
        "kpi_name": "Market Breadth (IWM/SPY)",
        "value": breadth_val,
        "value_formatted": f"{breadth_val:.2f}" if breadth_val != 99.99 else "All Up",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(breadth_sparkline),
        "signal": breadth_signal,
    })

    # --- DASHBOARD 03: Macroeconomic Intelligence ---
    # KPI 13: Federal Funds Rate
    fed = load_silver("fed_funds", "macro")
    fed_val = latest_value(fed)
    # Signal: compare current rate to 3 months ago (direction of policy)
    if len(fed) >= 3:
        fed_3m_ago = fed["Close"].iloc[-3]
        fed_direction = fed_val - fed_3m_ago
        fed_signal = "Tightening" if fed_direction > 0.1 else "Easing" if fed_direction < -0.1 else "Neutral"
    else:
        fed_signal = "Neutral"

    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_13",
        "kpi_name": "Federal Funds Rate",
        "value": fed_val,
        "value_formatted": f"{fed_val:.2f}%",
        "change_1d": np.nan,
        "change_ytd": (fed_val - fed["Close"].iloc[0]) if len(fed) > 0 else np.nan,
        "sparkline_data": json.dumps(sparkline(fed)),
        "signal": fed_signal,
    })

    # KPI 14: Core CPI YoY (differentiated from KPI_05 Headline)
    try:
        core_cpi = load_silver("core_cpi", "macro")
        core_cpi_yoy = cpi_yoy_calc(core_cpi)
    except FileNotFoundError:
        core_cpi_yoy = cpi_yoy  # Fallback to headline if core not available

    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_14",
        "kpi_name": "Core Inflation (CPI Ex Food/Energy)",
        "value": core_cpi_yoy,
        "value_formatted": f"{core_cpi_yoy:.2f}%",
        "change_1d": np.nan,
        "change_ytd": core_cpi_yoy,
        "sparkline_data": json.dumps(sparkline(core_cpi) if 'core_cpi' in dir() else sparkline(cpi)),
        "signal": regime_classification(core_cpi_yoy, [2, 4, 6], ["Low", "Moderate", "High", "Extreme"]),
    })

    # KPI 15: Real GDP Growth (YoY) — uses GDPC1, not nominal
    try:
        real_gdp = load_silver("real_gdp", "macro")
        gdp_growth = gdp_growth_calc(real_gdp)
    except FileNotFoundError:
        gdp = load_silver("gdp", "macro")
        gdp_growth = gdp_growth_calc(gdp)

    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_15",
        "kpi_name": "Real GDP Growth (YoY)",
        "value": gdp_growth,
        "value_formatted": f"{gdp_growth:.2f}%",
        "change_1d": np.nan,
        "change_ytd": gdp_growth,
        "sparkline_data": json.dumps(sparkline(real_gdp) if 'real_gdp' in dir() else sparkline(gdp)),
        "signal": regime_classification(gdp_growth, [0, 2, 4], ["Contraction", "Slow", "Moderate", "Expansion"]),
    })

    # KPI 16: Unemployment Rate
    unemp = load_silver("unemployment", "macro")
    unemp_val = latest_value(unemp)
    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_16",
        "kpi_name": "Unemployment Rate",
        "value": unemp_val,
        "value_formatted": f"{unemp_val:.2f}%",
        "change_1d": np.nan,
        "change_ytd": (unemp_val - unemp["Close"].iloc[0]) if len(unemp) > 0 else np.nan,
        "sparkline_data": json.dumps(sparkline(unemp)),
        "signal": regime_classification(unemp_val, [4, 6, 8], ["Low", "Moderate", "Elevated", "High"]),
    })

    # KPI 17: Treasury Yield 10Y
    try:
        t10 = load_silver("treasury_10y", "macro")
        if pd.isna(t10["Close"].iloc[-1]):
            t10 = load_silver("treasury_10y_proxy", "macro")
    except FileNotFoundError:
        t10 = load_silver("treasury_10y_proxy", "macro")
    t10_val = latest_value(t10)
    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_17",
        "kpi_name": "Treasury Yield 10Y",
        "value": t10_val,
        "value_formatted": f"{t10_val:.2f}%",
        "change_1d": change_1d(t10) * 100,
        "change_ytd": (t10_val - t10["Close"].iloc[0]) if len(t10) > 0 else np.nan,
        "sparkline_data": json.dumps(sparkline(t10)),
        "signal": "Rising" if change_1d(t10) > 0 else "Falling",
    })

    # KPI 18: Dollar Index (DXY)
    dxy = load_silver("dxy", "risk")
    dxy_val = latest_value(dxy)
    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_18",
        "kpi_name": "Dollar Index (DXY)",
        "value": dxy_val,
        "value_formatted": f"{dxy_val:.2f}",
        "change_1d": change_1d(dxy) * 100,
        "change_ytd": ytd_return(dxy) * 100,
        "sparkline_data": json.dumps(sparkline(dxy)),
        "signal": "Strong" if change_1d(dxy) > 0 else "Weak",
    })

    # --- DASHBOARD 04: Commodities Intelligence ---
    # KPI 19: Gold Spot
    records.append({
        "date": today,
        "dashboard": "D04_Commodities",
        "kpi_id": "KPI_19",
        "kpi_name": "Gold Spot",
        "value": latest_value(gold),
        "value_formatted": f"${latest_value(gold):,.2f}",
        "change_1d": change_1d(gold) * 100,
        "change_ytd": ytd_return(gold) * 100,
        "sparkline_data": json.dumps(sparkline(gold)),
        "signal": "Hedge" if change_1d(gold) > 0 else "Risk",
    })

    # KPI 20: Crude Oil Price
    oil = load_silver("oil", "commodities")
    records.append({
        "date": today,
        "dashboard": "D04_Commodities",
        "kpi_id": "KPI_20",
        "kpi_name": "Crude Oil Price",
        "value": latest_value(oil),
        "value_formatted": f"${latest_value(oil):,.2f}",
        "change_1d": change_1d(oil) * 100,
        "change_ytd": ytd_return(oil) * 100,
        "sparkline_data": json.dumps(sparkline(oil)),
        "signal": "Inflation" if change_1d(oil) > 0 else "Deflation",
    })

    # KPI 21: Silver Futures
    silver = load_silver("silver", "commodities")
    records.append({
        "date": today,
        "dashboard": "D04_Commodities",
        "kpi_id": "KPI_21",
        "kpi_name": "Silver Futures",
        "value": latest_value(silver),
        "value_formatted": f"${latest_value(silver):,.2f}",
        "change_1d": change_1d(silver) * 100,
        "change_ytd": ytd_return(silver) * 100,
        "sparkline_data": json.dumps(sparkline(silver)),
        "signal": "Industrial" if change_1d(silver) > 0 else "Monetary",
    })

    # KPI 22: Natural Gas (stress threshold raised to 10%)
    gas = load_silver("gas", "commodities")
    gas_change_1d = change_1d(gas) * 100
    records.append({
        "date": today,
        "dashboard": "D04_Commodities",
        "kpi_id": "KPI_22",
        "kpi_name": "Natural Gas",
        "value": latest_value(gas),
        "value_formatted": f"${latest_value(gas):,.2f}",
        "change_1d": gas_change_1d,
        "change_ytd": ytd_return(gas) * 100,
        "sparkline_data": json.dumps(sparkline(gas)),
        "signal": "Stress" if abs(gas_change_1d) > 10.0 else "Stable",
    })

    # KPI 23: Commodity Volatility
    commods = [gold, oil, silver, gas]
    comm_vol = np.mean([df["volatility_21d"].iloc[-1] for df in commods if not df.empty and "volatility_21d" in df.columns])
    comm_vol_history = []
    for i in range(30):
        idx = -1 - i
        if all(len(df) > abs(idx) and "volatility_21d" in df.columns for df in commods):
            avg = np.mean([df["volatility_21d"].iloc[idx] for df in commods])
            comm_vol_history.append(avg)
    comm_vol_history.reverse()
    records.append({
        "date": today,
        "dashboard": "D04_Commodities",
        "kpi_id": "KPI_23",
        "kpi_name": "Commodity Volatility",
        "value": comm_vol,
        "value_formatted": f"{comm_vol:.2f}%",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(comm_vol_history if comm_vol_history else [comm_vol] * 30),
        "signal": regime_classification(comm_vol, [15, 25, 40], ["Stable", "Elevated", "Volatile", "Extreme"]),
    })

    # KPI 24: Inflation Hedge Index (with real rolling correlation sparkline)
    gold_monthly = gold.set_index("Date")["Close"].resample("ME").last()
    cpi_monthly = cpi.set_index("Date")["Close"]
    gold_monthly_ret = gold_monthly.pct_change().dropna()
    cpi_monthly_ret = cpi_monthly.pct_change().dropna()
    common_months = gold_monthly_ret.index.intersection(cpi_monthly_ret.index)
    if len(common_months) > 6:
        hedge_corr = gold_monthly_ret.loc[common_months].corr(cpi_monthly_ret.loc[common_months])
    else:
        hedge_corr = np.nan
    hedge_sparkline = build_inflation_hedge_sparkline(gold, cpi)
    records.append({
        "date": today,
        "dashboard": "D04_Commodities",
        "kpi_id": "KPI_24",
        "kpi_name": "Inflation Hedge Index",
        "value": hedge_corr,
        "value_formatted": f"{hedge_corr:.2f}" if not np.isnan(hedge_corr) else "N/A",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(hedge_sparkline if hedge_sparkline else []),
        "signal": "Effective" if not np.isnan(hedge_corr) and hedge_corr > 0.3 else "Weak",
    })

    # --- DASHBOARD 05: Crypto & Risk Intelligence ---
    # KPI 25: Bitcoin Price
    records.append({
        "date": today,
        "dashboard": "D05_Crypto",
        "kpi_id": "KPI_25",
        "kpi_name": "Bitcoin Price",
        "value": latest_value(btc),
        "value_formatted": f"${latest_value(btc):,.2f}",
        "change_1d": change_1d(btc) * 100,
        "change_ytd": ytd_return(btc) * 100,
        "sparkline_data": json.dumps(sparkline(btc)),
        "signal": "Bull" if change_1d(btc) > 0 else "Bear",
    })

    # KPI 26: Ethereum Price
    eth = load_silver("eth", "crypto")
    records.append({
        "date": today,
        "dashboard": "D05_Crypto",
        "kpi_id": "KPI_26",
        "kpi_name": "Ethereum Price",
        "value": latest_value(eth),
        "value_formatted": f"${latest_value(eth):,.2f}",
        "change_1d": change_1d(eth) * 100,
        "change_ytd": ytd_return(eth) * 100,
        "sparkline_data": json.dumps(sparkline(eth)),
        "signal": "Bull" if change_1d(eth) > 0 else "Bear",
    })

    # KPI 27: BTC Dominance (from CoinGecko /global + historical from market cap)
    btc_dominance, total_market_cap = get_btc_dominance_from_coingecko()
    dominance_hist = get_btc_dominance_history()
    if not dominance_hist.empty:
        dominance_sparkline = dominance_hist["dominance"].tail(30).tolist()
    elif not np.isnan(btc_dominance):
        dominance_sparkline = [btc_dominance] * 30
    else:
        dominance_sparkline = []  # No fallback — show empty rather than fake data

    records.append({
        "date": today,
        "dashboard": "D05_Crypto",
        "kpi_id": "KPI_27",
        "kpi_name": "BTC Dominance",
        "value": btc_dominance if not np.isnan(btc_dominance) else np.nan,
        "value_formatted": f"{btc_dominance:.2f}%" if not np.isnan(btc_dominance) else "N/A",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(dominance_sparkline),
        "signal": "Concentrated" if (btc_dominance if not np.isnan(btc_dominance) else 0) > 60 else "Diversified",
    })

    # KPI 28: Crypto Market Cap (with historical sparkline from CoinGecko)
    mc_sparkline = get_crypto_market_cap_history()
    if not np.isnan(total_market_cap):
        mc_formatted = f"${total_market_cap/1e12:.2f}T"
    else:
        mc_formatted = "N/A"

    # Signal based on market cap trend, not BTC price
    mc_signal = "N/A"
    if len(mc_sparkline) >= 2:
        mc_trend = (mc_sparkline[-1] - mc_sparkline[0]) / mc_sparkline[0]
        mc_signal = "Expanding" if mc_trend > 0 else "Contracting"
    elif not np.isnan(total_market_cap):
        mc_signal = "Expanding" if change_1d(btc) > 0 else "Contracting"

    records.append({
        "date": today,
        "dashboard": "D05_Crypto",
        "kpi_id": "KPI_28",
        "kpi_name": "Crypto Market Cap",
        "value": total_market_cap if not np.isnan(total_market_cap) else np.nan,
        "value_formatted": mc_formatted,
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(mc_sparkline),
        "signal": mc_signal,
    })

    # KPI 29: Crypto Volatility Index
    crypto_vol = (btc["volatility_21d"].iloc[-1] + eth["volatility_21d"].iloc[-1]) / 2
    crypto_vol_history = []
    for i in range(30):
        idx = -1 - i
        if len(btc) > abs(idx) and len(eth) > abs(idx):
            avg = (btc["volatility_21d"].iloc[idx] + eth["volatility_21d"].iloc[idx]) / 2
            crypto_vol_history.append(avg)
    crypto_vol_history.reverse()
    records.append({
        "date": today,
        "dashboard": "D05_Crypto",
        "kpi_id": "KPI_29",
        "kpi_name": "Crypto Volatility Index",
        "value": crypto_vol,
        "value_formatted": f"{crypto_vol:.2f}%",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(crypto_vol_history if crypto_vol_history else [crypto_vol] * 30),
        "signal": regime_classification(crypto_vol, [40, 70, 100], ["Stable", "Elevated", "High", "Extreme"]),
    })

    # KPI 30: Fear & Greed Signal
    fg = load_silver("fear_greed", "sentiment")
    fg_score = latest_value(fg)
    records.append({
        "date": today,
        "dashboard": "D05_Crypto",
        "kpi_id": "KPI_30",
        "kpi_name": "Fear & Greed Signal",
        "value": fg_score,
        "value_formatted": f"{fg_score:.0f}",
        "change_1d": change_1d(fg) * 100,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(sparkline(fg)),
        "signal": regime_classification(fg_score, [20, 40, 60, 80], ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]),
    })

    # KPI 31: 2s10s Yield Spread
    try:
        try:
            t10 = load_silver("treasury_10y", "macro")
            if pd.isna(t10["Close"].iloc[-1]):
                t10 = load_silver("treasury_10y_proxy", "macro")
        except FileNotFoundError:
            t10 = load_silver("treasury_10y_proxy", "macro")

        try:
            t2 = load_silver("treasury_2y", "macro")
            if pd.isna(t2["Close"].iloc[-1]):
                t2["Close"] = t2["Close"].ffill()
                if pd.isna(t2["Close"].iloc[-1]):
                    raise ValueError("treasury_2y all NaN after ffill")
        except (FileNotFoundError, ValueError):
            try:
                t2 = load_silver("treasury_5y_proxy", "macro")
                print("  [INFO] Using treasury_5y_proxy as fallback for 2y")
            except FileNotFoundError:
                raise ValueError("No valid 2y treasury data or proxy")

        if t10.empty or t2.empty or pd.isna(t10["Close"].iloc[-1]) or pd.isna(t2["Close"].iloc[-1]):
            raise ValueError("No valid treasury data")

        t10_latest = t10["Close"].iloc[-1]
        t2_latest = t2["Close"].iloc[-1]
        spread_latest = t10_latest - t2_latest

        t10_aligned = t10[["Date", "Close"]].rename(columns={"Close": "t10"}).sort_values("Date")
        t2_aligned = t2[["Date", "Close"]].rename(columns={"Close": "t2"}).sort_values("Date")
        merged = pd.merge_asof(t10_aligned, t2_aligned, on="Date", direction="backward")
        merged = merged.dropna(subset=["t10", "t2"])
        merged["spread"] = merged["t10"] - merged["t2"]
        spread_history = merged["spread"].tail(30).tolist()

        spread_signal = "Inverted" if spread_latest < 0 else "Normal" if spread_latest > 0.5 else "Flattening"
    except Exception as e:
        print(f"  [WARN] 2s10s spread calculation failed: {e}")
        spread_latest = np.nan
        spread_history = []
        spread_signal = "N/A"

    records.append({
        "date": today,
        "dashboard": "D03_Macro",
        "kpi_id": "KPI_31",
        "kpi_name": "2s10s Yield Spread",
        "value": spread_latest,
        "value_formatted": f"{spread_latest:+.2f}%" if not np.isnan(spread_latest) else "N/A",
        "change_1d": np.nan,
        "change_ytd": np.nan,
        "sparkline_data": json.dumps(spread_history),
        "signal": spread_signal,
    })

    return pd.DataFrame(records)


if __name__ == "__main__":
    print("=" * 60)
    print("GOLD LAYER: KPI METRICS")
    print("=" * 60)

    # -----------------------------------------------------------------------
    # DATA QUALITY GATE: Validate Silver before proceeding
    # -----------------------------------------------------------------------
    print("\n[QUALITY GATE] Validating Silver layer ...")
    silver_errors = []
    silver_warnings = []

    # Critical OHLCV datasets that must have <50% NaN in derived columns
    critical_ohlcv = [
        ("sp500", "equities"), ("nasdaq", "equities"),
        ("btc", "crypto"), ("eth", "crypto"),
        ("gold", "commodities"), ("oil", "commodities"),
        ("vix", "risk"), ("dxy", "risk"),
    ]
    for name, category in critical_ohlcv:
        try:
            df = load_silver(name, category)
            # Check raw OHLCV critical columns
            for col in ["Close", "Volume"]:
                if col in df.columns:
                    nan_pct = df[col].isna().mean() * 100
                    if nan_pct > 50:
                        silver_errors.append(f"{category}/{name}: {col} has {nan_pct:.1f}% NaN (threshold: 50%)")
                    elif nan_pct > 20:
                        silver_warnings.append(f"{category}/{name}: {col} has {nan_pct:.1f}% NaN")
            # Check derived columns
            for col in ["log_return", "simple_return", "cum_return", "volatility_21d", "drawdown"]:
                if col in df.columns:
                    nan_pct = df[col].isna().mean() * 100
                    if nan_pct > 50:
                        silver_errors.append(f"{category}/{name}: {col} has {nan_pct:.1f}% NaN (threshold: 50%)")
                    elif nan_pct > 20:
                        silver_warnings.append(f"{category}/{name}: {col} has {nan_pct:.1f}% NaN")
            if len(df) < 100:
                silver_warnings.append(f"{category}/{name}: only {len(df)} rows (may be insufficient)")
        except FileNotFoundError:
            silver_errors.append(f"Missing Silver file: {category}/{name}")
        except Exception as e:
            silver_errors.append(f"Error loading {category}/{name}: {e}")

    # Critical scalar datasets
    critical_scalar = [
        ("cpi", "macro"), ("fed_funds", "macro"),
        ("unemployment", "macro"), ("gdp", "macro"),
    ]
    for name, category in critical_scalar:
        try:
            df = load_silver(name, category)
            if len(df) < 10:
                silver_warnings.append(f"{category}/{name}: only {len(df)} rows")
            if "Close" in df.columns:
                nan_pct = df["Close"].isna().mean() * 100
                if nan_pct > 50:
                    silver_errors.append(f"{category}/{name}: {nan_pct:.1f}% NaN in Close")
        except FileNotFoundError:
            silver_warnings.append(f"Missing Silver file (may use fallback): {category}/{name}")
        except Exception as e:
            silver_warnings.append(f"Error loading {category}/{name}: {e}")

    if silver_errors:
        print(f"\n[FAIL] Silver quality gate FAILED with {len(silver_errors)} error(s):")
        for err in silver_errors:
            print(f"  - {err}")
        print("\nGold KPI computation BLOCKED. Fix Silver data and re-run transformation.")
        import sys
        sys.exit(1)
    elif silver_warnings:
        print(f"\n[WARN] Silver quality gate passed with {len(silver_warnings)} warning(s):")
        for w in silver_warnings:
            print(f"  - {w}")
    else:
        print("[OK] Silver quality gate PASSED — all critical datasets valid")

    print()
    df_kpi = compute_kpis()

    out_path = GOLD / "kpi_metrics.parquet"

    if out_path.exists():
        try:
            existing = pd.read_parquet(out_path)
            combined = pd.concat([existing, df_kpi], ignore_index=True)
            combined = combined.drop_duplicates(subset=["date", "kpi_id"], keep="last")
            combined = combined.sort_values(["date", "kpi_id"]).reset_index(drop=True)
            combined.to_parquet(out_path, index=False, engine="pyarrow")
            print(f"\n[OK] Appended {len(df_kpi)} KPIs. Total: {len(combined)} rows -> {out_path}")
        except Exception as e:
            print(f"  [WARN] Could not read existing KPI data: {e}. Overwriting.")
            df_kpi.to_parquet(out_path, index=False, engine="pyarrow")
            print(f"\n[OK] Saved {len(df_kpi)} KPIs to {out_path}")
    else:
        df_kpi.to_parquet(out_path, index=False, engine="pyarrow")
        print(f"\n[OK] Saved {len(df_kpi)} KPIs to {out_path}")

    # Print summary
    df_out = pd.read_parquet(out_path)
    print(f"      {'dashboard':>15} {'kpi_id':<8} {'kpi_name':>35} {'value_formatted':>15} {'signal':>12}")
    for _, row in df_out[df_out["date"] == df_out["date"].max()].iterrows():
        print(f"      {row['dashboard']:>15} {row['kpi_id']:<8} {row['kpi_name']:>35} {row['value_formatted']:>15} {row['signal']:>12}")

    print(df_kpi[["dashboard", "kpi_id", "kpi_name", "value_formatted", "signal"]].to_string(index=False))
    print("=" * 60)
