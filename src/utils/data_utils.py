"""
Graphite Alpha Terminal — Shared Data Utilities
Common functions used across Silver/Gold transformations and dashboards.
"""
import pandas as pd


def merge_macro_to_daily(
    macro_df: pd.DataFrame,
    daily_df: pd.DataFrame,
    macro_col: str = "Close",
) -> pd.DataFrame:
    """Merge native-frequency macro data to daily price data using merge_asof.

    This is the correct way to join macro indicators to daily data without
    forward-fill corruption. The macro value is carried forward only at
    join time, preserving the original observation frequency.

    Args:
        macro_df: DataFrame with Date + macro_col (native frequency).
        daily_df: DataFrame with Date column (daily frequency).
        macro_col: Name of the value column in macro_df (default "Close").

    Returns:
        daily_df with additional column macro_{macro_col} containing
        the most recent macro value for each date.
    """
    macro_sorted = (
        macro_df[["Date", macro_col]]
        .sort_values("Date")
        .rename(columns={macro_col: f"macro_{macro_col}"})
    )
    daily_sorted = daily_df.sort_values("Date")

    return pd.merge_asof(
        daily_sorted,
        macro_sorted,
        on="Date",
        direction="backward",
    )


def compute_sector_momentum(
    sector_dfs: dict[str, pd.DataFrame],
    window: int = 63,
) -> pd.DataFrame:
    """Compute momentum score for sector ETFs.

    Momentum = (price / SMA_63 - 1) * 100, scaled to 0-100 range.

    Args:
        sector_dfs: Dict mapping sector name -> DataFrame with Date, Close.
        window: Lookback window for SMA (default 63 trading days ~ 3 months).

    Returns:
        DataFrame with columns: sector, momentum_score, price, change_1d.
    """
    records = []
    for name, df in sector_dfs.items():
        df = df.sort_values("Date").copy()
        sma = df["Close"].rolling(window, min_periods=42).mean()
        momentum = ((df["Close"].iloc[-1] / sma.iloc[-1]) - 1) * 100 if pd.notna(sma.iloc[-1]) else 0

        # Scale to 0-100 for display (clamp)
        scaled = max(0, min(100, 50 + momentum * 5))

        change_1d = 0
        if len(df) > 1:
            change_1d = ((df["Close"].iloc[-1] / df["Close"].iloc[-2]) - 1) * 100

        records.append({
            "sector": name,
            "momentum_score": round(scaled, 1),
            "price": df["Close"].iloc[-1],
            "change_1d": round(change_1d, 2),
        })

    return pd.DataFrame(records).sort_values("momentum_score", ascending=False)
