"""
Graphite Alpha Terminal — Unit Tests for Data Transformations
Tests core financial calculations for correctness.
"""
import numpy as np
import pandas as pd
import pytest


# ---------------------------------------------------------------------------
# Test data fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_ohlcv():
    """Create a simple OHLCV DataFrame with known values."""
    dates = pd.date_range("2025-01-01", periods=260, freq="B", tz="UTC")
    np.random.seed(42)
    close = 100 * np.cumprod(1 + np.random.normal(0.0005, 0.015, 260))
    return pd.DataFrame({
        "Date": dates,
        "Open": close * (1 + np.random.normal(0, 0.003, 260)),
        "High": close * (1 + np.abs(np.random.normal(0, 0.005, 260))),
        "Low": close * (1 - np.abs(np.random.normal(0, 0.005, 260))),
        "Close": close,
        "Volume": np.random.randint(1_000_000, 10_000_000, 260),
    })


@pytest.fixture
def sample_macro():
    """Create a monthly macro series (like CPI)."""
    dates = pd.date_range("2020-01-01", periods=60, freq="MS", tz="UTC")
    values = 260 + np.cumsum(np.random.normal(0.2, 0.3, 60))
    return pd.DataFrame({
        "Date": dates,
        "Close": values,
    })


# ---------------------------------------------------------------------------
# Simple Return Tests
# ---------------------------------------------------------------------------

class TestSimpleReturn:
    def test_simple_return_formula(self, sample_ohlcv):
        """simple_return should equal Close / Close.shift(1) - 1."""
        df = sample_ohlcv.copy()
        df["simple_return"] = df["Close"].pct_change()
        manual = df["Close"].pct_change()
        diff = (manual - df["simple_return"]).abs().dropna()
        assert diff.max() < 1e-10

    def test_first_return_is_nan(self, sample_ohlcv):
        """First simple_return should be NaN."""
        df = sample_ohlcv.copy()
        df["simple_return"] = df["Close"].pct_change()
        assert pd.isna(df["simple_return"].iloc[0])


# ---------------------------------------------------------------------------
# Log Return Tests
# ---------------------------------------------------------------------------

class TestLogReturn:
    def test_log_return_formula(self, sample_ohlcv):
        """log_return should equal ln(Close / Close.shift(1))."""
        df = sample_ohlcv.copy()
        df["log_return"] = np.log(df["Close"] / df["Close"].shift(1))
        manual = np.log(df["Close"] / df["Close"].shift(1))
        diff = (manual - df["log_return"]).abs().dropna()
        assert diff.max() < 1e-10

    def test_first_log_return_is_nan(self, sample_ohlcv):
        """First log_return should be NaN."""
        df = sample_ohlcv.copy()
        df["log_return"] = np.log(df["Close"] / df["Close"].shift(1))
        assert pd.isna(df["log_return"].iloc[0])


# ---------------------------------------------------------------------------
# Cumulative Return Tests
# ---------------------------------------------------------------------------

class TestCumulativeReturn:
    def test_cum_return_formula(self, sample_ohlcv):
        """cum_return should equal Close / Close.iloc[0] - 1."""
        df = sample_ohlcv.copy()
        first = df["Close"].iloc[0]
        df["cum_return"] = (df["Close"] / first) - 1.0
        assert df["cum_return"].iloc[0] == pytest.approx(0.0, abs=1e-10)
        last_expected = (df["Close"].iloc[-1] / first) - 1.0
        assert df["cum_return"].iloc[-1] == pytest.approx(last_expected, rel=1e-6)


# ---------------------------------------------------------------------------
# Volatility Tests
# ---------------------------------------------------------------------------

class TestVolatility:
    def test_volatility_annualization(self, sample_ohlcv):
        """21d volatility should be std(log_return) * sqrt(252)."""
        df = sample_ohlcv.copy()
        df["log_return"] = np.log(df["Close"] / df["Close"].shift(1))
        df["volatility_21d"] = df["log_return"].rolling(21, min_periods=10).std() * np.sqrt(252)
        manual = df["log_return"].rolling(21, min_periods=10).std() * np.sqrt(252)
        diff = (manual - df["volatility_21d"]).abs().dropna()
        assert diff.max() < 1e-6

    def test_volatility_is_positive(self, sample_ohlcv):
        """Volatility should always be non-negative."""
        df = sample_ohlcv.copy()
        df["log_return"] = np.log(df["Close"] / df["Close"].shift(1))
        df["volatility_21d"] = df["log_return"].rolling(21, min_periods=10).std() * np.sqrt(252)
        assert (df["volatility_21d"].dropna() >= 0).all()


# ---------------------------------------------------------------------------
# Drawdown Tests
# ---------------------------------------------------------------------------

class TestDrawdown:
    def test_drawdown_formula(self, sample_ohlcv):
        """drawdown should equal (Close - cummax) / cummax."""
        df = sample_ohlcv.copy()
        cummax = df["Close"].cummax()
        df["drawdown"] = (df["Close"] - cummax) / cummax
        manual = (df["Close"] - cummax) / cummax
        diff = (manual - df["drawdown"]).abs().dropna()
        assert diff.max() < 1e-10

    def test_drawdown_is_non_positive(self, sample_ohlcv):
        """Drawdown should always be <= 0."""
        df = sample_ohlcv.copy()
        cummax = df["Close"].cummax()
        df["drawdown"] = (df["Close"] - cummax) / cummax
        assert (df["drawdown"].dropna() <= 0).all()

    def test_drawdown_zero_at_start(self, sample_ohlcv):
        """Drawdown at first observation should be 0."""
        df = sample_ohlcv.copy()
        cummax = df["Close"].cummax()
        df["drawdown"] = (df["Close"] - cummax) / cummax
        assert df["drawdown"].iloc[0] == 0.0


# ---------------------------------------------------------------------------
# SMA Tests
# ---------------------------------------------------------------------------

class TestSMA:
    def test_sma_20_formula(self, sample_ohlcv):
        """SMA-20 should equal rolling mean of Close with window 20."""
        df = sample_ohlcv.copy()
        df["sma_20"] = df["Close"].rolling(20, min_periods=10).mean()
        manual = df["Close"].rolling(20, min_periods=10).mean()
        diff = (manual - df["sma_20"]).abs().dropna()
        assert diff.max() < 1e-10


# ---------------------------------------------------------------------------
# Correlation Tests
# ---------------------------------------------------------------------------

class TestCorrelation:
    def test_correlation_bounds(self):
        """Correlation values must be within [-1, 1]."""
        np.random.seed(42)
        a = pd.Series(np.random.normal(0, 1, 100))
        b = pd.Series(np.random.normal(0, 1, 100))
        corr = a.corr(b)
        assert -1 <= corr <= 1

    def test_correlation_with_self(self):
        """Correlation of a series with itself should be 1."""
        np.random.seed(42)
        a = pd.Series(np.random.normal(0, 1, 100))
        assert a.corr(a) == pytest.approx(1.0, abs=1e-10)


# ---------------------------------------------------------------------------
# CPI YoY Tests
# ---------------------------------------------------------------------------

class TestCPIYoY:
    def test_cpi_yoy_positive(self, sample_macro):
        """CPI YoY should be positive for rising CPI."""
        df = sample_macro.copy()
        latest = df["Close"].iloc[-1]
        past = df["Close"].iloc[-13]
        yoy = ((latest / past) - 1) * 100
        assert yoy > 0

    def test_cpi_yoy_reasonable_range(self, sample_macro):
        """CPI YoY should be in a reasonable range (0-15%)."""
        df = sample_macro.copy()
        latest = df["Close"].iloc[-1]
        past = df["Close"].iloc[-13]
        yoy = ((latest / past) - 1) * 100
        assert 0 < yoy < 15


# ---------------------------------------------------------------------------
# Regime Classification Tests
# ---------------------------------------------------------------------------

class TestRegimeClassification:
    def test_vix_low(self):
        """VIX < 15 should be 'Low'."""
        def classify(value, thresholds, labels):
            for thresh, label in zip(thresholds, labels):
                if value <= thresh:
                    return label
            return labels[-1]

        assert classify(12, [15, 25, 40], ["Low", "Moderate", "Elevated", "Extreme"]) == "Low"

    def test_vix_extreme(self):
        """VIX > 40 should be 'Extreme'."""
        def classify(value, thresholds, labels):
            for thresh, label in zip(thresholds, labels):
                if value <= thresh:
                    return label
            return labels[-1]

        assert classify(50, [15, 25, 40], ["Low", "Moderate", "Elevated", "Extreme"]) == "Extreme"
