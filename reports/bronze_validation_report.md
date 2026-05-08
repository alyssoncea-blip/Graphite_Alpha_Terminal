# Bronze Layer Data Quality Validation Report
**Generated:** 2026-05-07 03:21 UTC
**Total Datasets:** 28
**Total Rows:** 65,556
**Pass:** 17 | **Warn:** 11 | **Error:** 0

---

## Summary by Category

| Category | Datasets | Rows | Status |
|----------|----------|------|--------|
| commodities | 4 | 11,406 | PASS |
| crypto | 5 | 10,989 | WARN |
| equities | 7 | 19,964 | PASS |
| macro | 10 | 17,492 | WARN |
| risk | 2 | 5,705 | PASS |

---

## Dataset Details

### commodities/crude_oil_wti
- **Path:** `bronze\commodities\crude_oil_wti\crude_oil_wti.parquet`
- **Status:** PASS
- **Rows:** 2,851
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### commodities/gold_futures
- **Path:** `bronze\commodities\gold_futures\gold_futures.parquet`
- **Status:** PASS
- **Rows:** 2,851
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### commodities/natural_gas_futures
- **Path:** `bronze\commodities\natural_gas_futures\natural_gas_futures.parquet`
- **Status:** PASS
- **Rows:** 2,853
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### commodities/silver_futures
- **Path:** `bronze\commodities\silver_futures\silver_futures.parquet`
- **Status:** PASS
- **Rows:** 2,851
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### crypto/btc_usd
- **Path:** `bronze\crypto\btc_usd\btc_usd.parquet`
- **Status:** PASS
- **Rows:** 4,144
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-01 to 2026-05-07
- **Missing Values:** 0.0%
- **Issues:** None

### crypto/btc_usd_coingecko
- **Path:** `bronze\crypto\btc_usd\btc_usd_coingecko.parquet`
- **Status:** PASS
- **Rows:** 365
- **Columns:** Date, Open, High, Low, Close, Volume, market_cap, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2025-05-08 to 2026-05-07
- **Missing Values:** 0.0%
- **Issues:** None

### crypto/eth_usd
- **Path:** `bronze\crypto\eth_usd\eth_usd.parquet`
- **Status:** PASS
- **Rows:** 3,101
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2017-11-09 to 2026-05-07
- **Missing Values:** 0.0%
- **Issues:** None

### crypto/eth_usd_coingecko
- **Path:** `bronze\crypto\eth_usd\eth_usd_coingecko.parquet`
- **Status:** PASS
- **Rows:** 365
- **Columns:** Date, Open, High, Low, Close, Volume, market_cap, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2025-05-08 to 2026-05-07
- **Missing Values:** 0.0%
- **Issues:** None

### crypto/fear_greed_index
- **Path:** `bronze\crypto\fear_greed_index\fear_greed_index.parquet`
- **Status:** WARN
- **Rows:** 3,014
- **Columns:** Date, score, classification, _source, _ingested_at, year, month
- **Date Range:** 2018-02-01 to 2026-05-07
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### equities/aapl
- **Path:** `bronze\equities\aapl\aapl.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### equities/amzn
- **Path:** `bronze\equities\amzn\amzn.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### equities/msft
- **Path:** `bronze\equities\msft\msft.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### equities/nasdaq_composite
- **Path:** `bronze\equities\nasdaq_composite\nasdaq_composite.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### equities/nvda
- **Path:** `bronze\equities\nvda\nvda.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### equities/sp500_etf
- **Path:** `bronze\equities\sp500_etf\sp500_etf.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### equities/tsla
- **Path:** `bronze\equities\tsla\tsla.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### macro/cpi_us
- **Path:** `bronze\macro\cpi_us\cpi_us.parquet`
- **Status:** WARN
- **Rows:** 134
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-01 to 2026-03-01
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### macro/dxy_fred
- **Path:** `bronze\macro\dxy_fred\dxy_fred.parquet`
- **Status:** WARN
- **Rows:** 2,825
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-01
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### macro/fed_funds_rate
- **Path:** `bronze\macro\fed_funds_rate\fed_funds_rate.parquet`
- **Status:** WARN
- **Rows:** 136
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-01 to 2026-04-01
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### macro/gdp_us
- **Path:** `bronze\macro\gdp_us\gdp_us.parquet`
- **Status:** WARN
- **Rows:** 45
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-01 to 2026-01-01
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### macro/treasury_10y
- **Path:** `bronze\macro\treasury_10y\treasury_10y.parquet`
- **Status:** WARN
- **Rows:** 2,836
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-05
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### macro/treasury_10y_proxy
- **Path:** `bronze\macro\treasury_10y_proxy\treasury_10y_proxy.parquet`
- **Status:** WARN
- **Rows:** 2,851
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Value'}

### macro/treasury_13w_proxy
- **Path:** `bronze\macro\treasury_13w_proxy\treasury_13w_proxy.parquet`
- **Status:** WARN
- **Rows:** 2,844
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Value'}

### macro/treasury_2y
- **Path:** `bronze\macro\treasury_2y\treasury_2y.parquet`
- **Status:** WARN
- **Rows:** 2,836
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-05
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### macro/treasury_5y_proxy
- **Path:** `bronze\macro\treasury_5y_proxy\treasury_5y_proxy.parquet`
- **Status:** WARN
- **Rows:** 2,851
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Value'}

### macro/unemployment
- **Path:** `bronze\macro\unemployment\unemployment.parquet`
- **Status:** WARN
- **Rows:** 134
- **Columns:** Date, Value, _series_id, _source, _ingested_at, year, month
- **Date Range:** 2015-01-01 to 2026-03-01
- **Missing Values:** 0.0%
- **Issues:**
  - Missing expected columns: {'Open', 'Volume', 'High', 'Close', 'Low'}

### risk/dxy
- **Path:** `bronze\risk\dxy\dxy.parquet`
- **Status:** PASS
- **Rows:** 2,853
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

### risk/vix
- **Path:** `bronze\risk\vix\vix.parquet`
- **Status:** PASS
- **Rows:** 2,852
- **Columns:** Date, Close, High, Low, Open, Volume, _symbol, _source, _ingested_at, year, month
- **Date Range:** 2015-01-02 to 2026-05-06
- **Missing Values:** 0.0%
- **Issues:** None

---

## Recommendations

- **WARNINGS:** Review warnings. Some may be acceptable (e.g., placeholders for missing API keys).
- Ensure FRED_API_KEY is set to populate macroeconomic indicators.
- Consider adding intraday data sources for volume profile and intraday volatility charts.