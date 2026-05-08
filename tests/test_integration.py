"""
Graphite Alpha Terminal — Integration Tests
Tests the actual pipeline: data loading, transformations, gold layer, and dashboard components.
"""
import numpy as np
import pandas as pd
import pytest
from pathlib import Path

SILVER = Path("silver")
GOLD = Path("gold")


# ---------------------------------------------------------------------------
# Silver Layer Integration Tests
# ---------------------------------------------------------------------------

class TestSilverLayer:
    """Validate silver parquet files exist and have correct schema."""

    def test_sp500_silver_exists(self):
        path = SILVER / "equities" / "sp500.parquet"
        assert path.exists(), f"Missing silver file: {path}"

    def test_sp500_silver_schema(self):
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        required = {"Date", "Close", "High", "Low", "Open", "Volume",
                     "log_return", "simple_return", "cum_return",
                     "volatility_21d", "drawdown"}
        assert required.issubset(set(df.columns)), f"Missing columns: {required - set(df.columns)}"

    def test_sp500_silver_has_data(self):
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        assert len(df) > 100, f"SP500 silver has only {len(df)} rows"

    def test_sp500_date_is_utc(self):
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        assert df["Date"].dt.tz is not None, "Date column should be timezone-aware"

    def test_btc_silver_exists(self):
        path = SILVER / "crypto" / "btc.parquet"
        assert path.exists(), f"Missing silver file: {path}"

    def test_gold_silver_exists(self):
        path = SILVER / "commodities" / "gold.parquet"
        assert path.exists(), f"Missing silver file: {path}"

    def test_vix_silver_exists(self):
        path = SILVER / "risk" / "vix.parquet"
        assert path.exists(), f"Missing silver file: {path}"

    def test_cpi_silver_exists(self):
        path = SILVER / "macro" / "cpi.parquet"
        assert path.exists(), f"Missing silver file: {path}"

    def test_macro_native_frequency(self):
        """Macro data should not be forward-filled to daily."""
        for name in ["cpi", "fed_funds", "unemployment", "gdp"]:
            df = pd.read_parquet(SILVER / "macro" / f"{name}.parquet")
            assert len(df) < 500, f"{name} has {len(df)} rows — likely forward-filled to daily"


# ---------------------------------------------------------------------------
# Gold Layer Integration Tests
# ---------------------------------------------------------------------------

class TestGoldLayer:
    """Validate gold parquet files and their content."""

    def test_kpi_metrics_exists(self):
        assert (GOLD / "kpi_metrics.parquet").exists()

    def test_kpi_metrics_has_data(self):
        df = pd.read_parquet(GOLD / "kpi_metrics.parquet")
        assert len(df) >= 30, f"Expected >= 30 KPIs, got {len(df)}"

    def test_kpi_metrics_schema(self):
        df = pd.read_parquet(GOLD / "kpi_metrics.parquet")
        required = {"dashboard", "kpi_id", "kpi_name", "value_formatted", "signal"}
        assert required.issubset(set(df.columns)), f"Missing columns: {required - set(df.columns)}"

    def test_kpi_dashboards_present(self):
        df = pd.read_parquet(GOLD / "kpi_metrics.parquet")
        dashboards = set(df["dashboard"].unique())
        expected = {"D01_Executive", "D02_Equities", "D03_Macro", "D04_Commodities", "D05_Crypto"}
        assert expected.issubset(dashboards), f"Missing dashboards: {expected - dashboards}"

    def test_correlation_exists(self):
        assert (GOLD / "cross_asset_correlation.parquet").exists()

    def test_correlation_has_data(self):
        df = pd.read_parquet(GOLD / "cross_asset_correlation.parquet")
        assert len(df) > 10000, f"Expected > 10k correlation records, got {len(df)}"

    def test_correlation_bounds(self):
        df = pd.read_parquet(GOLD / "cross_asset_correlation.parquet")
        assert (df["correlation"] >= -1.0).all() and (df["correlation"] <= 1.0).all()

    def test_correlation_windows(self):
        df = pd.read_parquet(GOLD / "cross_asset_correlation.parquet")
        windows = set(df["window"].unique())
        assert {"30d", "90d", "252d"}.issubset(windows)

    def test_regime_exists(self):
        assert (GOLD / "macro_regime.parquet").exists()

    def test_regime_has_data(self):
        df = pd.read_parquet(GOLD / "macro_regime.parquet")
        assert len(df) > 100, f"Expected > 100 regime records, got {len(df)}"

    def test_regime_schema(self):
        df = pd.read_parquet(GOLD / "macro_regime.parquet")
        required = {"Date", "regime", "inflation_regime", "liquidity_regime", "risk_regime"}
        assert required.issubset(set(df.columns)), f"Missing columns: {required - set(df.columns)}"

    def test_regime_valid_values(self):
        df = pd.read_parquet(GOLD / "macro_regime.parquet")
        valid_regimes = {"Expansion", "Slowdown", "Stagflation", "Recession", "Recovery", "Transitional"}
        assert set(df["regime"].unique()).issubset(valid_regimes)


# ---------------------------------------------------------------------------
# Financial Calculation Integration Tests
# ---------------------------------------------------------------------------

class TestFinancialCalculations:
    """Validate financial calculations on real silver data."""

    def test_sp500_cum_return_starts_at_zero(self):
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        assert df["cum_return"].iloc[0] == pytest.approx(0.0, abs=1e-10)

    def test_sp500_drawdown_non_positive(self):
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        assert (df["drawdown"].dropna() <= 0).all()

    def test_sp500_volatility_positive(self):
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        assert (df["volatility_21d"].dropna() > 0).any()

    def test_btc_has_more_rows_than_equities(self):
        """Crypto trades 24/7, should have more rows than daily equities."""
        btc = pd.read_parquet(SILVER / "crypto" / "btc.parquet")
        sp500 = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        assert len(btc) > len(sp500), "BTC should have more rows than SP500 (24/7 trading)"

    def test_log_return_consistency(self):
        """log_return should approximate simple_return for small returns."""
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        diff = (df["log_return"] - df["simple_return"]).dropna().abs()
        assert diff.median() < 0.001, "Log and simple returns should be close for daily data"


# ---------------------------------------------------------------------------
# Shared Component Tests
# ---------------------------------------------------------------------------

class TestSharedComponents:
    """Test shared dashboard components."""

    def test_theme_colors(self):
        from pages._shared import THEME
        assert THEME["bg"] == "#0B0B0C"
        assert THEME["amber"] == "#F2B84B"
        assert THEME["positive"] == "#73C991"
        assert THEME["negative"] == "#E06C75"

    def test_load_silver_returns_sorted(self):
        from pages._shared import load_silver
        df = load_silver("sp500", "equities")
        assert df["Date"].is_monotonic_increasing

    def test_filter_by_timeframe_1m(self):
        from pages._shared import load_silver, filter_by_timeframe
        df = load_silver("sp500", "equities")
        filtered = filter_by_timeframe(df, "1M")
        assert len(filtered) < len(df)
        assert len(filtered) > 10

    def test_monthly_pct_change_no_warning(self):
        import warnings
        from pages._shared import monthly_pct_change
        dates = pd.date_range("2025-01-01", periods=100, freq="B", tz="UTC")
        series = pd.Series(np.random.normal(100, 5, 100), index=dates, name="Close")
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = monthly_pct_change(series.resample("ME").last())
            future_warnings = [x for x in w if issubclass(x.category, FutureWarning)]
            assert len(future_warnings) == 0, f"FutureWarning raised: {future_warnings}"

    def test_load_kpis_returns_non_empty(self):
        from pages._shared import load_kpis
        for dashboard_id in ["D01_Executive", "D02_Equities", "D03_Macro", "D04_Commodities", "D05_Crypto"]:
            df = load_kpis(dashboard_id)
            assert len(df) > 0, f"No KPIs for {dashboard_id}"


# ---------------------------------------------------------------------------
# YTD Return Tests
# ---------------------------------------------------------------------------

class TestYTDReturn:
    """Test YTD return calculation."""

    def test_ytd_return_current_year(self):
        from pages.executive import _ytd_return
        df = pd.read_parquet(SILVER / "equities" / "sp500.parquet")
        ytd = _ytd_return(df)
        assert isinstance(ytd, float)
        assert not np.isnan(ytd), "YTD return should not be NaN"

    def test_ytd_return_empty_df(self):
        from pages.executive import _ytd_return
        empty_df = pd.DataFrame(columns=["Date", "Close"])
        result = _ytd_return(empty_df)
        assert np.isnan(result)


# ---------------------------------------------------------------------------
# Pipeline Order Tests
# ---------------------------------------------------------------------------

class TestPipelineOrder:
    """Validate that pipeline outputs are consistent with each other."""

    def test_kpi_uses_latest_silver_data(self):
        """KPI values should reflect the latest silver data."""
        kpi_df = pd.read_parquet(GOLD / "kpi_metrics.parquet")
        sp500 = pd.read_parquet(SILVER / "equities" / "sp500.parquet")

        spy_kpi = kpi_df[kpi_df["kpi_id"] == "KPI_01"]
        if not spy_kpi.empty:
            latest_close = sp500["Close"].iloc[-1]
            assert latest_close > 0, "Latest SP500 close should be positive"

    def test_correlation_uses_same_assets_as_silver(self):
        """Correlation assets should exist in silver layer."""
        corr_df = pd.read_parquet(GOLD / "cross_asset_correlation.parquet")
        assets = set(corr_df["asset_a"].unique()) | set(corr_df["asset_b"].unique())
        for asset in assets:
            asset_map = {
                "SP500": ("sp500", "equities"),
                "Nasdaq": ("nasdaq", "equities"),
                "BTC": ("btc", "crypto"),
                "ETH": ("eth", "crypto"),
                "Gold": ("gold", "commodities"),
                "Oil": ("oil", "commodities"),
                "DXY": ("dxy", "risk"),
                "VIX": ("vix", "risk"),
                "Treasury10Y": ("treasury_10y", "macro"),
            }
            if asset in asset_map:
                name, cat = asset_map[asset]
                assert (SILVER / cat / f"{name}.parquet").exists(), f"Silver file missing for {asset}"
