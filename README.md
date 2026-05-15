# Graphite Alpha Terminal

**Institutional Financial Intelligence Platform**

![Dashboard Preview](./docs/screenshots/Executive.png)
![Executive Dashboard](./docs/screenshots/Executive.png)
![Equities Dashboard](./docs/screenshots/equities.png)
![Macro Dashboard](./docs/screenshots/macro.png)
![Commodities Dashboard](./docs/screenshots/commodities.png)
![Crypto Dashboard](./docs/screenshots/crypto.png)
---

## Executive Summary

Graphite Alpha Terminal is a production-grade institutional financial analytics platform engineered for cross-asset intelligence, macroeconomic regime detection, and real-time market monitoring. It serves portfolio managers, macro strategists, risk analysts, and executive stakeholders who require consolidated visibility into equities, fixed income, commodities, crypto, and macroeconomic indicators through a single unified interface.

The platform ingests data from multiple institutional sources, processes it through a medallion architecture (Bronze/Silver/Gold), computes 31 pre-built KPIs with signal classification, and renders 5 interactive dashboards inspired by Bloomberg Terminal and BlackRock analytics systems. It transforms raw market data into actionable intelligence — enabling faster decision cycles, earlier risk detection, and deeper cross-asset correlation analysis.

---

## Platform Overview

Graphite Alpha Terminal operates as a **complete data product** spanning the full analytics lifecycle:

| Layer | Function | Output |
|-------|----------|--------|
| **Ingestion** | Multi-source API extraction | Raw immutable datasets |
| **Engineering** | Schema normalization, feature engineering | Cleaned, derived metrics |
| **Modeling** | KPI computation, correlation analysis, regime classification | Business-ready analytical tables |
| **Visualization** | 5 interactive dashboards with institutional aesthetics | Executive-grade intelligence |

The platform monitors **cross-asset relationships** (equities vs. crypto vs. commodities vs. treasuries), detects **macroeconomic regimes** (Expansion, Slowdown, Stagflation, Recession, Recovery), computes **rolling correlations** across 30d/90d/252d windows, and delivers **real-time signal classification** for every KPI. It is designed for analysts who need to see the entire market in one place, understand how assets interact, and identify regime shifts before they become consensus.

---

## Data Engineering Architecture

The platform implements a production-style data pipeline with four distinct processing stages:

### Ingestion Pipelines

Three parallel ingestion scripts extract data from external APIs into the Bronze layer:

- **`ingest_yahoo.py`** — Pulls OHLCV data for equities (SP500, Nasdaq, AAPL, NVDA, MSFT, TSLA, AMZN), sector ETFs (10 GICS sectors), market breadth proxies (Russell 2000, Nasdaq 100), commodities (Gold, Oil, Silver, Natural Gas), risk indicators (VIX, VIX3M, DXY), and treasury yield proxies via `yfinance`.
- **`ingest_fred.py`** — Extracts macroeconomic series from FRED: CPI, Core CPI, Federal Funds Rate, Unemployment, GDP, Real GDP, DXY, and treasury yields (2Y, 3Y, 5Y, 7Y, 10Y) via `fredapi`.
- **`ingest_crypto.py`** — Fetches BTC/ETH OHLCV + market cap from CoinGecko REST API and Fear & Greed Index from Alternative.me.

Each ingestion run appends `_ingested_at` timestamps, preserves source schema, and writes immutable Parquet files partitioned by asset category.

### Processing Orchestration

`run_ingestion.py` orchestrates the full Bronze ingestion as a sequential pipeline, executing each source script independently and continuing on partial failure. This ensures resilience — if one API is unavailable, other sources still populate.

### Normalization & Feature Engineering

`transform_silver.py` reads all Bronze files and applies category-specific transformations:

- **OHLCV assets**: Computes log returns, simple returns, cumulative returns, 21-day and 252-day annualized volatility, running maximum, drawdown, 20/50/200-day SMAs, and 252-day z-scores. Adds time partitions (year, month, quarter, day_of_week).
- **Scalar macro data**: Preserves native frequency (monthly/quarterly) — **no forward-fill corruption**. Computes period-over-period changes and YoY deltas. Provides a `merge_asof` helper for joining macro to daily data at query time.

### Validation & Quality Gates

Every pipeline stage enforces quality gates:

- **Bronze gate** (before Silver transform): Blocks if >50% NaN in Close/Volume columns. Warns on empty files.
- **Silver gate** (before Gold KPI): Blocks if >50% NaN in critical derived columns (log_return, volatility_21d, drawdown). Warns at >20%. Validates minimum row counts.

### Analytical Serving Layer

Three Gold-layer scripts compute business-ready tables:

- **`gold_kpi.py`** — Computes 31 KPIs with formatted values, signals, and sparkline data. Appends to historical KPI table with deduplication.
- **`gold_correlation.py`** — Builds rolling cross-asset correlation matrices (30d/90d/252d) for 9 assets using pairwise complete observations. Produces 825,604+ correlation records.
- **`gold_regime.py`** — Classifies daily macro regimes using rule-based logic on GDP, unemployment, CPI, Fed Funds, and yield curve data. Outputs regime, inflation, liquidity, and risk sentiment classifications.

---

## Medallion Architecture

### Bronze Layer — Raw Ingestion

The Bronze layer is the **immutable historical storage** for all raw data ingested from external APIs.

**Characteristics:**
- Schema preserved exactly as returned by source APIs
- Every record tagged with `_source`, `_symbol`, and `_ingested_at`
- No transformations, no deduplication, no type coercion
- Organized by category: `equities/`, `sectors/`, `breadth/`, `commodities/`, `risk/`, `macro/`, `crypto/`

**Datasets ingested:**

| Category | Assets | Source | Frequency |
|----------|--------|--------|-----------|
| Equities | SP500, Nasdaq, AAPL, NVDA, MSFT, TSLA, AMZN | Yahoo Finance | Daily |
| Sectors | Technology, Energy, Financials, Healthcare, Industrials, Staples, Discretionary, Utilities, Real Estate, Materials | Yahoo Finance | Daily |
| Breadth | Russell 2000, Nasdaq 100 | Yahoo Finance | Daily |
| Commodities | Gold, Crude Oil WTI, Silver, Natural Gas | Yahoo Finance | Daily |
| Risk | VIX, VIX3M, DXY | Yahoo Finance | Daily |
| Macro | Treasury 10Y/5Y/13W proxies | Yahoo Finance | Daily |
| Macro | CPI, Core CPI, Fed Funds, Unemployment, GDP, Real GDP, DXY, Treasury 2Y/3Y/5Y/7Y/10Y | FRED | Monthly/Quarterly |
| Crypto | BTC, ETH (OHLCV + market cap) | CoinGecko | Daily |
| Sentiment | Fear & Greed Index | Alternative.me | Daily |

### Silver Layer — Transformed & Engineered

The Silver layer is where raw data becomes **analytically usable**.

**Transformations applied:**

| Transformation | Description | Applied To |
|---------------|-------------|------------|
| Schema normalization | Ensures uniform Date/Open/High/Low/Close/Volume columns | All OHLCV |
| Log returns | `ln(Close_t / Close_t-1)` for statistical modeling | All OHLCV |
| Simple returns | `(Close_t - Close_t-1) / Close_t-1` for P&L display | All assets |
| Cumulative returns | `(Close_t / Close_0) - 1` for performance comparison | All assets |
| Volatility 21d | Rolling 21-day std of log returns × √252 (annualized) | All OHLCV |
| Volatility 252d | Rolling 252-day std of log returns × √252 | All OHLCV |
| Drawdown | `(Close - RunningMax) / RunningMax` | All OHLCV |
| SMA 20/50/200 | Simple moving averages for trend analysis | All OHLCV |
| Z-score 252d | `(Close - 252d Mean) / 252d Std` for valuation context | All OHLCV |
| Time partitions | year, month, quarter, day_of_week derived columns | All OHLCV |
| YoY change | 12-period pct change for macro series | Scalar macro |

**Key design principle:** Macro data (CPI, GDP, Fed Funds) is kept at its native frequency. No forward-fill interpolation corrupts the temporal integrity. A `merge_asof` helper enables joining macro to daily data at query time with backward-fill semantics.

### Gold Layer — Business-Ready Analytics

The Gold layer produces **dashboard-ready analytical tables** consumed directly by the visualization layer.

| Table | Records | Description |
|-------|---------|-------------|
| `kpi_metrics.parquet` | 62+ rows (31 KPIs × snapshots) | Pre-computed KPIs with formatted values, signals, sparkline data, and 1d/YTD changes |
| `cross_asset_correlation.parquet` | 825,604+ | Rolling pairwise correlations (30d/90d/252d) across 9 cross-asset instruments |
| `macro_regime.parquet` | 2,853+ | Daily regime classification: macro regime, inflation regime, liquidity regime, risk regime |

**KPI Framework (31 KPIs):**

| ID | KPI | Dashboard | Signal Logic |
|----|-----|-----------|-------------|
| KPI_01 | S&P 500 YTD Performance | Executive | Positive/Negative |
| KPI_02 | Nasdaq Composite Level | Executive | Positive/Negative |
| KPI_03 | Bitcoin Market Price | Executive | Positive/Negative |
| KPI_04 | Gold Spot Price | Executive | Hedge/Risk |
| KPI_05 | US Inflation (CPI YoY) | Executive | Low/Moderate/High/Extreme |
| KPI_06 | VIX Volatility Index | Executive | Low/Moderate/Elevated/Extreme |
| KPI_07 | Best Performing Stock | Equities | Leadership |
| KPI_08 | Worst Performing Stock | Equities | Weakness |
| KPI_09 | SPY Average Volume (21D) | Equities | Liquid/Thin |
| KPI_10 | SPY Max Drawdown | Equities | Shallow/Moderate/Deep/Crash |
| KPI_11 | SPY 21D Realized Volatility | Equities | Stable/Elevated/High/Extreme |
| KPI_12 | Market Breadth (IWM/SPY) | Equities | Healthy/Neutral/Weak |
| KPI_13 | Federal Funds Rate | Macro | Tightening/Easing/Neutral |
| KPI_14 | Core Inflation (CPI Ex Food/Energy) | Macro | Low/Moderate/High/Extreme |
| KPI_15 | Real GDP Growth (YoY) | Macro | Contraction/Slow/Moderate/Expansion |
| KPI_16 | Unemployment Rate | Macro | Low/Moderate/Elevated/High |
| KPI_17 | Treasury Yield 10Y | Macro | Rising/Falling |
| KPI_18 | Dollar Index (DXY) | Macro | Strong/Weak |
| KPI_19 | Gold Spot | Commodities | Hedge/Risk |
| KPI_20 | Crude Oil Price | Commodities | Inflation/Deflation |
| KPI_21 | Silver Futures | Commodities | Industrial/Monetary |
| KPI_22 | Natural Gas | Commodities | Stress/Stable |
| KPI_23 | Commodity Volatility | Commodities | Stable/Elevated/Volatile/Extreme |
| KPI_24 | Inflation Hedge Index | Commodities | Effective/Weak |
| KPI_25 | Bitcoin Price | Crypto | Bull/Bear |
| KPI_26 | Ethereum Price | Crypto | Bull/Bear |
| KPI_27 | BTC Dominance | Crypto | Concentrated/Diversified |
| KPI_28 | Crypto Market Cap | Crypto | Expanding/Contracting |
| KPI_29 | Crypto Volatility Index | Crypto | Stable/Elevated/High/Extreme |
| KPI_30 | Fear & Greed Signal | Crypto | Extreme Fear → Extreme Greed |
| KPI_31 | 2s10s Yield Spread | Macro | Inverted/Normal/Flattening |

---

## Project Structure

```
graphite-alpha-terminal/
│
├── app.py                          # Dash multi-page application entry point
├── requirements.txt                # Python dependencies
├── docker-compose.yml              # Container orchestration
├── Dockerfile                      # Container image definition
│
├── data/
│   ├── bronze/                     # Raw immutable ingestion layer
│   ├── silver/                     # Transformed + engineered features
│   └── gold/                       # Business-ready analytical tables
│
├── src/
│   ├── run_ingestion.py            # Bronze ingestion orchestrator
│   ├── ingest_yahoo.py             # Yahoo Finance OHLCV extractor
│   ├── ingest_fred.py              # FRED macro series extractor
│   ├── ingest_crypto.py            # CoinGecko + Alternative.me extractor
│   ├── transform_silver.py         # Silver layer transformations
│   ├── gold_kpi.py                 # KPI computation engine
│   ├── gold_correlation.py         # Rolling cross-asset correlations
│   ├── gold_regime.py              # Macro regime classification
│   ├── validate_*.py               # Data quality validation scripts
│   └── utils/                      # Shared utility modules
│
├── pages/
│   ├── __init__.py
│   ├── _shared.py                  # Shared components, theme, helpers
│   ├── executive.py                # Dashboard 01 — Executive Overview
│   ├── equities.py                 # Dashboard 02 — Equities Intelligence
│   ├── macro.py                    # Dashboard 03 — Macroeconomic Intelligence
│   ├── commodities.py              # Dashboard 04 — Commodities Intelligence
│   └── crypto.py                   # Dashboard 05 — Crypto & Risk Intelligence
│
├── assets/                         # CSS styling (institutional theme)
├── docs/
│   └── screenshots/                # Dashboard reference images
├── notebooks/                      # Exploratory analysis
├── tests/                          # Unit tests for transformations
├── reports/                        # Generated analytical reports
└── config/                         # Environment configuration
```

---

## Data Sources

| Source | Data Provided | Analytical Role | Consumed By |
|--------|--------------|-----------------|-------------|
| **FRED** | CPI, Core CPI, Fed Funds Rate, Unemployment, GDP, Real GDP, Treasury yields (2Y–10Y), DXY | Macroeconomic regime detection, inflation monitoring, monetary policy analysis, yield curve construction | Macro Dashboard, Executive Dashboard, Regime Engine |
| **Yahoo Finance** | SP500, Nasdaq, individual equities, sector ETFs, commodities (Gold, Oil, Silver, Gas), VIX, DXY proxy, treasury yield proxies | Equity performance tracking, volatility monitoring, commodity price analysis, market breadth | All 5 dashboards, Correlation Engine, KPI Engine |
| **CoinGecko** | BTC/ETH OHLCV, market cap, global market dominance | Crypto price monitoring, dominance calculation, market cap estimation | Crypto Dashboard, Executive Dashboard |
| **Alternative.me** | Fear & Greed Index (0–100) | Market sentiment classification, contrarian signal detection | Crypto Dashboard |

---

## Dashboard Ecosystem

### Dashboard 01 — Executive Overview

**Route:** `/executive`

The Executive Overview is the platform's command center — a single-screen view of the entire market landscape. It answers the question: *"What is the market telling us right now?"*

**Objective:** Provide C-suite executives and portfolio managers with an immediate, high-signal snapshot of cross-asset performance, risk conditions, and market regime.

**KPI System (6 cards):**
- **S&P 500 Performance** — YTD return with signal classification (Positive/Negative). Measures broad market direction and institutional capital flow.
- **Nasdaq Composite** — Current level with 1-day change. Tracks technology sector leadership and growth equity sentiment.
- **Bitcoin Market Price** — Current price with YTD return. Monitors digital asset adoption and risk appetite.
- **Gold Spot Price** — Current price with Hedge/Risk signal. Indicates safe-haven demand and inflation hedging behavior.
- **US Inflation (CPI YoY)** — Year-over-year CPI change classified as Low/Moderate/High/Extreme. Core macroeconomic pressure gauge.
- **VIX Volatility Index** — Current VIX level classified as Low/Moderate/Elevated/Extreme. Market fear indicator and options-implied volatility.

**Visual Intelligence Layer:**

| Component | Description | Analytical Value |
|-----------|-------------|-----------------|
| **Global Market Composite Timeline** | Normalized cumulative returns for SP500, Nasdaq, BTC, and Gold on a single axis. Timeframe-selectable (1M–5Y). | Cross-asset performance comparison. Identifies which asset class is leading/lagging. |
| **Asset Class YTD Performance** | Horizontal bar chart showing YTD returns for Equities, Bitcoin, Gold, and Oil. Color-coded positive/negative. | Quick allocation performance assessment. |
| **Top Movers Panel** | Sorted table of 8 assets with price, daily %, and volume. | Identifies immediate momentum and liquidity concentration. |
| **Market Breadth Indicator** | 20-day rolling advancing/declining ratio for SP500. | Measures rally health — broad participation vs. narrow leadership. |
| **Sector Rotation Monitor** | 3-month momentum for 10 GICS sectors (Technology through Materials). | Identifies sector leadership shifts and cyclical/defensive rotation. |
| **Intraday Volatility Monitor** | 21-day rolling annualized volatility for SP500. | Tracks volatility regime changes and risk environment shifts. |
| **Cross-Asset Correlation Matrix (90d)** | Heatmap of pairwise correlations across SP500, Nasdaq, BTC, Gold, Oil, DXY. | Reveals diversification breakdown and risk concentration. |
| **Market Regime Indicator** | Displays current macro regime, inflation regime, liquidity regime, and risk sentiment from Gold layer. | Executive-level regime awareness for strategic positioning. |

![Executive Dashboard](./docs/screenshots/Executive.png)

---

### Dashboard 02 — Equities Intelligence

**Route:** `/equities`

Institutional equity monitoring with deep technical analysis, momentum scoring, and flow detection.

**Objective:** Enable equity analysts and portfolio managers to assess individual stock performance, sector momentum, volatility conditions, and institutional flow patterns.

**KPI System (6 cards):**
- **Best Performing Stock** — YTD leader among AAPL, NVDA, MSFT, TSLA, AMZN with Leadership signal.
- **Worst Performing Stock** — YTD laggard with Weakness signal. Identifies relative underperformance.
- **SPY Average Volume (21D)** — 21-day average volume classified as Liquid/Thin. Measures market participation depth.
- **SPY Max Drawdown** — Maximum peak-to-trough decline classified as Shallow/Moderate/Deep/Crash.
- **SPY 21D Realized Volatility** — Annualized 21-day volatility. Stable/Elevated/High/Extreme classification.
- **Market Breadth (IWM/SPY)** — Small-cap vs. large-cap relative strength ratio. Healthy/Neutral/Weak signal.

**Visual Intelligence Layer:**

| Component | Description | Analytical Value |
|-----------|-------------|-----------------|
| **Institutional Equity Performance** | Normalized cumulative returns for AAPL, NVDA, MSFT, TSLA, AMZN. | Cross-stock performance comparison and leadership identification. |
| **Candlestick Analysis** | OHLC candlestick with MA20/MA50 overlays and volume bars. Ticker-selectable. | Technical analysis with moving average crossovers and volume confirmation. |
| **Volume Profile** | Horizontal histogram of volume by price level (20 bins). | Identifies high-volume support/resistance zones and liquidity concentrations. |
| **Sector Momentum (3M)** | 63-day momentum for 10 GICS sectors. | Sector rotation detection and cyclical positioning signals. |
| **Intraday Volatility Monitor** | 21-day rolling volatility for SP500. | Volatility regime tracking for options and risk management. |
| **Equity Correlation Matrix (90d)** | 5×5 rolling correlation heatmap for AAPL, NVDA, MSFT, TSLA, AMZN. | Portfolio concentration risk and diversification analysis. |
| **Institutional Flow Indicator** | Composite signal based on volume spikes, momentum acceleration, breadth, and volatility. Accumulation/Distribution/Neutral/Risk Reduction. | Detects institutional buying/selling pressure. |

![Equities Dashboard](./docs/screenshots/equities.png)

---

### Dashboard 03 — Macroeconomic Intelligence

**Route:** `/macro`

Central bank monitoring, macroeconomic regime detection, and monetary policy analytics.

**Objective:** Provide macro strategists and fixed income analysts with real-time visibility into monetary policy, inflation dynamics, yield curve structure, and economic cycle positioning.

**KPI System (7 cards):**
- **Federal Funds Rate** — Current rate with Tightening/Easing/Neutral signal based on 3-month direction.
- **Core Inflation (CPI Ex Food/Energy)** — Core CPI YoY classified Low/Moderate/High/Extreme. Underlying inflation pressure.
- **Real GDP Growth (YoY)** — Real GDP growth classified Contraction/Slow/Moderate/Expansion. Economic cycle position.
- **Unemployment Rate** — Current rate classified Low/Moderate/Elevated/High. Labor market health.
- **Treasury Yield 10Y** — Current 10Y yield with Rising/Falling signal. Benchmark risk-free rate.
- **Dollar Index (DXY)** — Current DXY level with Strong/Weak signal. Global USD strength.
- **2s10s Yield Spread** — 10Y minus 2Y spread. Inverted/Normal/Flattening classification. Recession predictor.

**Visual Intelligence Layer:**

| Component | Description | Analytical Value |
|-----------|-------------|-----------------|
| **Central Bank Policy Timeline** | Fed Funds Rate, CPI YoY, and Treasury 10Y on dual-axis. | Monetary policy trajectory and inflation response analysis. |
| **Yield Curve Structure** | Current yield curve from 2Y to 10Y with inversion zone detection. | Yield curve shape analysis and recession signal monitoring. |
| **US Inflation Rate (CPI YoY)** | Year-over-year CPI change with regional expansion note. | Inflation pressure tracking. |
| **GDP Trend Monitor** | Quarterly GDP growth rate with fill visualization. | Economic growth trajectory and cycle positioning. |
| **Employment Stability** | Unemployment rate trend over time. | Labor market health and Phillips curve dynamics. |
| **Interest Rates vs Equity Returns** | Fed Funds vs. S&P 500/Nasdaq cumulative returns on dual-axis. | Rate-equity relationship and monetary transmission analysis. |
| **Macro Correlation Matrix (Monthly)** | Monthly correlation heatmap: Inflation, Interest Rates, GDP, Unemployment, DXY, S&P 500. | Cross-macro variable relationship analysis. |
| **Economic Regime Indicator** | Active regime display (Expansion/Slowdown/Stagflation/Recession/Recovery) with input breakdown. | Macro regime classification for strategic asset allocation. |

![Macro Dashboard](./docs/screenshots/macro.png)

---

### Dashboard 04 — Commodities Intelligence

**Route:** `/commodities`

Commodity supercycle monitoring, inflation transmission analysis, and geopolitical stress detection.

**Objective:** Enable commodity analysts and inflation strategists to track energy markets, precious metals dynamics, supply shocks, and commodity-driven inflation signals.

**KPI System (6 cards):**
- **Gold Spot** — Current price with Hedge/Risk signal. Safe-haven and inflation hedge indicator.
- **Crude Oil Price** — Current WTI price with Inflation/Deflation signal. Energy-driven inflation pressure.
- **Silver Futures** — Current price with Industrial/Monetary signal. Dual-use commodity indicator.
- **Natural Gas** — Current price with Stress/Stable signal (>10% daily move threshold). Energy volatility gauge.
- **Commodity Volatility** — Average 21-day volatility across Gold, Oil, Silver, Gas. Stable/Elevated/Volatile/Extreme.
- **Inflation Hedge Index** — Rolling 12-month correlation between Gold returns and CPI changes. Effective/Weak signal.

**Visual Intelligence Layer:**

| Component | Description | Analytical Value |
|-----------|-------------|-----------------|
| **Commodity Supercycle Timeline** | Normalized cumulative returns for Gold, Oil, Silver, Natural Gas. | Cross-commodity performance and supercycle phase identification. |
| **Energy Market Structure** | Oil and Natural Gas price trends on single axis. | Energy complex dynamics and relative pricing. |
| **Precious Metals Strength** | Gold and Silver prices with Gold/Silver ratio overlay on dual-axis. | Monetary vs. industrial demand analysis. |
| **Commodity Correlation Monitor** | Rolling 12-month correlations: Oil vs CPI, Gold vs DXY. | Inflation transmission and currency hedge effectiveness. |
| **Supply Shock Monitor** | Oil 21-day volatility with fill visualization. | Supply disruption detection and geopolitical risk proxy. |
| **Inflation Hedge Performance** | Gold vs CPI indexed to base=100 (monthly). | Gold's effectiveness as an inflation hedge over time. |
| **Commodity Risk Matrix (Monthly)** | Correlation heatmap: Oil, Gold, Inflation, DXY, Treasury. | Cross-asset risk transmission in commodity markets. |
| **Geopolitical Stress Indicator** | Composite signal from oil volatility, gas spikes, and safe-haven demand. Commodity Shock/Geopolitical Stress/Stable. | Geopolitical risk assessment through commodity price action. |

![Commodities Dashboard](./docs/screenshots/commodities.png)

---

### Dashboard 05 — Crypto & Risk Intelligence

**Route:** `/crypto`

Institutional crypto monitoring, macro-risk analysis, and volatility structure assessment.

**Objective:** Provide digital asset analysts and risk managers with real-time visibility into crypto market dynamics, traditional market correlation, volatility distribution, and sentiment extremes.

**KPI System (7 cards):**
- **Bitcoin Price** — Current BTC price with Bull/Bear signal. Primary digital asset benchmark.
- **Ethereum Price** — Current ETH price with Bull/Bear signal. Smart contract platform benchmark.
- **BTC Dominance** — BTC market cap percentage from CoinGecko global data. Concentrated/Diversified signal. Measures altcoin rotation.
- **Crypto Market Cap** — Total crypto market cap estimated from CoinGecko. Expanding/Contracting signal.
- **Crypto Volatility Index** — Average 21-day volatility for BTC and ETH. Stable/Elevated/High/Extreme.
- **Fear & Greed Signal** — Alternative.me index (0–100). Extreme Fear → Extreme Greed classification. Contrarian sentiment indicator.

**Visual Intelligence Layer:**

| Component | Description | Analytical Value |
|-----------|-------------|-----------------|
| **Crypto Market Structure Timeline** | Normalized cumulative returns for BTC, ETH, Nasdaq, Gold. | Crypto vs. traditional asset performance comparison. |
| **BTC Dominance Structure** | Historical BTC dominance from CoinGecko market cap data. | Market concentration analysis and altcoin cycle detection. |
| **Crypto Liquidity Monitor** | Table with BTC/ETH price, 24h change, volume, and volatility. | Liquidity depth and trading activity assessment. |
| **Correlation vs Nasdaq** | Rolling 30-day correlation of BTC and ETH vs. Nasdaq. | Crypto-traditional market integration tracking. |
| **Volatility Distribution** | Histogram of BTC 21-day volatility (30 bins). | Volatility regime characterization and tail risk assessment. |
| **Risk-On / Risk-Off Indicator** | Composite signal from VIX, BTC volatility, DXY, and Nasdaq trend. Risk-On/Transitional/Risk-Off. | Cross-market risk sentiment classification. |
| **Crypto Correlation Matrix (Monthly)** | Monthly correlation heatmap: BTC, ETH, Nasdaq, Gold, DXY, Treasury. | Crypto diversification analysis and macro sensitivity. |

![Crypto Dashboard](./docs/screenshots/crypto.png)

---

## KPI Framework

The KPI architecture operates as an **institutional decision system** — not just a collection of metrics, but a structured analytical framework.

**Design Principles:**

- **Signal Classification:** Every KPI carries a categorical signal (e.g., Positive/Negative, Hedge/Risk, Tightening/Easing) derived from threshold-based rules. Signals enable at-a-glance regime awareness.
- **Cross-Asset Correlations:** Rolling correlation matrices (30d/90d/252d) compute pairwise relationships across equities, crypto, commodities, currencies, and fixed income. Detects diversification breakdown and risk concentration.
- **Rolling Calculations:** All volatility metrics use rolling windows (21-day for short-term, 252-day for long-term) with annualization (×√252). Moving averages use 20/50/200-day windows.
- **Volatility Scoring:** Each asset class has a volatility KPI with regime classification (Stable/Elevated/High/Extreme), enabling cross-asset volatility comparison.
- **Market Regime Classification:** Rule-based regime detection using GDP growth, unemployment, CPI, Fed Funds, and yield curve inversion. Five regimes: Expansion, Slowdown, Stagflation, Recession, Recovery.
- **Macroeconomic Overlays:** CPI, GDP, and Fed Funds are computed at native frequency and joined to daily data via `merge_asof`, preserving temporal integrity without forward-fill corruption.

---

## Visualization & UX Strategy

The platform's visual design follows a **Bloomberg Terminal-inspired aesthetic** — dense, information-rich, and purpose-built for analytical decision-making.

**Graphite Amber Theme:**

| Element | Hex | Purpose |
|---------|-----|---------|
| Background | `#0B0B0C` | Deep graphite base — reduces eye strain during extended monitoring |
| Panels | `#121214` | Slightly elevated surfaces for chart containers |
| Cards | `#18181B` | KPI card backgrounds with subtle elevation |
| Borders | `#2A2A2F` | Thin structural dividers — minimal visual noise |
| Primary Text | `#F5F2EA` | Warm off-white for readability against dark backgrounds |
| Amber Highlight | `#F2B84B` | Primary accent color — draws attention to key data points |
| Positive | `#73C991` | Muted green for gains — avoids neon/gaming aesthetics |
| Negative | `#E06C75` | Soft red for losses — clear but not alarming |

**Typography:** IBM Plex Sans (UI), Inter (data labels), IBM Plex Mono (numerical values). Monospace for all KPI values ensures digit alignment and rapid scanning.

**Chart Philosophy:**
- Plotly charts with `paper_bgcolor='#0B0B0C'` and `plot_bgcolor='#0B0B0C'`
- Thin amber lines for primary data series
- Muted grid lines (`#2A2A2F`) — present but non-distracting
- Transparent legend backgrounds — no visual obstruction
- No mode bars — clean, terminal-like appearance
- Responsive layouts — adapts to screen size without losing information density

**Why this design:** Institutional analysts spend hours monitoring markets. The dark theme reduces eye fatigue. The amber accent provides a consistent visual anchor. The dense layout maximizes information per screen. The absence of animations, rounded corners, and decorative elements eliminates distraction. Every pixel serves analytical clarity.

---

## System Design

```
┌─────────────────────────────────────────────────────────────────┐
│                        DATA SOURCES                              │
│  FRED API  │  Yahoo Finance  │  CoinGecko  │  Alternative.me    │
└────────┬────────────┬───────────────┬────────────┬──────────────┘
         │            │               │            │
         ▼            ▼               ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                     INGESTION LAYER                              │
│  ingest_yahoo.py  │  ingest_fred.py  │  ingest_crypto.py        │
│  ↓                │  ↓               │  ↓                       │
│  Raw OHLCV        │  Macro series    │  Crypto + Sentiment      │
└────────┬────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BRONZE LAYER                                │
│  Immutable Parquet files │ Source-tagged │ Ingestion timestamps  │
│  equities/ sectors/ commodities/ risk/ macro/ crypto/            │
└────────┬────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SILVER LAYER                                  │
│  transform_silver.py                                             │
│  Schema normalization │ Returns │ Volatility │ Drawdown │ SMA    │
│  Macro: native frequency preserved │ merge_asof for daily join  │
└────────┬────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                       GOLD LAYER                                 │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────┐   │
│  │ gold_kpi.py  │  │ gold_correlation │  │  gold_regime.py  │   │
│  │ 31 KPIs      │  │ 30d/90d/252d     │  │ Regime           │   │
│  │ + signals    │  │ cross-asset corr │  │ classification   │   │
│  └──────┬───────┘  └────────┬─────────┘  └────────┬─────────┘   │
└─────────┼───────────────────┼─────────────────────┼─────────────┘
          │                   │                     │
          ▼                   ▼                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                     KPI ENGINE                                   │
│  kpi_metrics.parquet  │  cross_asset_correlation.parquet        │
│  macro_regime.parquet │  Signal classification + sparklines     │
└────────┬────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DASHBOARD LAYER                               │
│  app.py (Dash multi-page)                                        │
│  ┌──────────┐ ┌──────────┐ ┌───────┐ ┌────────────┐ ┌────────┐ │
│  │Executive │ │ Equities │ │ Macro │ │Commodities │ │ Crypto │ │
│  │Overview  │ │Intelligence│ │Intell.│ │Intelligence│ │ & Risk │ │
│  └──────────┘ └──────────┘ └───────┘ └────────────┘ └────────┘ │
└────────┬────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                       END USER                                   │
│  Portfolio Managers │ Macro Strategists │ Risk Analysts │ Execs  │
└─────────────────────────────────────────────────────────────────┘
```

**Processing Lifecycle:**

1. **Extraction** — APIs queried on scheduled runs. Data written to Bronze as immutable Parquet.
2. **Validation** — Bronze quality gate checks for NaN thresholds and file integrity.
3. **Transformation** — Silver layer computes derived metrics. Macro data preserved at native frequency.
4. **Validation** — Silver quality gate validates derived column completeness.
5. **Aggregation** — Gold layer computes KPIs, correlations, and regime classifications.
6. **Serving** — Dash application loads Gold tables and renders interactive dashboards.
7. **Interaction** — Users filter by timeframe, select tickers, and explore correlations in real-time.

---

## Tech Stack

| Category | Technologies |
|----------|-------------|
| **Data Engineering** | Python, Pandas, PyArrow, Parquet |
| **Analytics** | NumPy, rolling statistics, correlation analysis, regime classification |
| **Visualization** | Plotly, Dash, Dash Bootstrap Components |
| **APIs** | yFinance, FRED API (`fredapi`), CoinGecko REST, Alternative.me |
| **Infrastructure** | Docker, Docker Compose, python-dotenv |

---

## How to Run

### Prerequisites

- Python 3.10+
- FRED API key (set as `FRED_API_KEY` in `.env`)

### Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your FRED_API_KEY
```

### Run Full Pipeline

```bash
# Step 1: Ingest raw data (Bronze layer)
python src/run_ingestion.py

# Step 2: Transform to Silver layer
python src/transform_silver.py

# Step 3: Compute Gold layer analytics
python src/gold_kpi.py
python src/gold_correlation.py
python src/gold_regime.py
```

### Launch Dashboard

```bash
python app.py
```

Access at `http://127.0.0.1:8050`

### Docker

```bash
docker-compose up
```

---

## Business Impact

| Dimension | Impact |
|-----------|--------|
| **Decision Acceleration** | Consolidates 5 analytical domains into a single interface. Eliminates context-switching between Bloomberg, FRED, and crypto platforms. |
| **Macroeconomic Awareness** | Real-time regime detection (Expansion/Slowdown/Stagflation/Recession/Recovery) enables proactive positioning before consensus shifts. |
| **Volatility Detection** | 21-day and 252-day rolling volatility across all asset classes with regime classification. Early warning for risk environment changes. |
| **Liquidity Monitoring** | Volume analysis, breadth indicators, and flow detection reveal institutional participation patterns and market depth. |
| **Cross-Asset Visibility** | Rolling correlation matrices (30d/90d/252d) expose diversification breakdown and hidden risk concentrations across equities, crypto, commodities, and fixed income. |
| **Operational Intelligence** | Automated pipeline with quality gates ensures data reliability. No manual spreadsheet consolidation. |
| **Strategic Value** | 31 pre-computed KPIs with signal classification provide immediate analytical context. Reduces time-to-insight from hours to seconds. |
| **Risk Reduction** | Regime classification, yield curve inversion detection, and correlation breakdown monitoring enable earlier risk identification. |
| **Executive Decision Support** | KPI strip with sparklines and signals provides C-suite visibility without requiring analytical expertise. |

---

## Extensibility

The platform is designed for evolution. Current architecture supports the following expansion paths:

| Evolution Path | Description |
|----------------|-------------|
| **Real-Time Streaming** | Replace batch ingestion with Kafka pipelines for intraday data streaming and sub-minute KPI updates |
| **Machine Learning** | Add forecasting engines for volatility prediction, regime classification via ML models, and anomaly detection |
| **Alert Systems** | Institutional alerting based on KPI threshold breaches, correlation spikes, and regime transitions |
| **Cloud Deployment** | Migrate to AWS/GCP with S3/GCS storage, Airflow orchestration, and ECS/EKS container orchestration |
| **Distributed Processing** | Introduce Spark or DuckDB for large-scale correlation computation and historical backtesting |
| **Portfolio Optimization** | Add mean-variance optimization, risk parity allocation, and efficient frontier analysis |
| **Additional Data Sources** | Integrate OECD data for global inflation, Bloomberg ESG scores, options flow data, and geopolitical event feeds |
| **Advanced Visualization** | Add 3D correlation surfaces, animated regime timelines, and interactive portfolio simulation tools |
| **API Layer** | Expose KPI and correlation data via REST API for integration with external systems and mobile applications |

---

*Graphite Alpha Terminal — Institutional Financial Intelligence Platform*
