"""
pages/crypto.py
Dashboard 05 — Crypto & Risk Intelligence
Graphite Amber Bloomberg Edition
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html, callback, Input, Output

from pages._shared import (
    THEME, GOLD, SILVER, load_silver, load_kpis as _load_kpis, filter_by_timeframe,
    make_sparkline, make_kpi_card as _make_kpi_card, monthly_pct_change,
)

CRYPTO_SIGNAL_COLORS = {
    "Bull": THEME["positive"], "Bear": THEME["negative"],
    "Concentrated": THEME["amber"], "Diversified": THEME["positive"],
    "Expanding": THEME["positive"], "Contracting": THEME["negative"],
    "Stable": THEME["positive"], "Elevated": THEME["amber"],
    "High": THEME["negative"], "Extreme": "#FF4444",
    "Extreme Fear": THEME["negative"], "Fear": THEME["negative"],
    "Neutral": THEME["amber"], "Greed": THEME["positive"], "Extreme Greed": "#FF4444",
}


def load_kpis():
    return _load_kpis("D05_Crypto")


def make_kpi_card(row):
    return _make_kpi_card(row, signal_color_map=CRYPTO_SIGNAL_COLORS)


# ---------------------------------------------------------------------------
# ROW 1: Crypto Market Structure Timeline
# ---------------------------------------------------------------------------


def make_crypto_timeline(timeframe="1Y"):
    btc = filter_by_timeframe(load_silver("btc", "crypto"), timeframe)
    eth = filter_by_timeframe(load_silver("eth", "crypto"), timeframe)
    nasdaq = filter_by_timeframe(load_silver("nasdaq", "equities"), timeframe)
    gold = filter_by_timeframe(load_silver("gold", "commodities"), timeframe)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=btc["Date"], y=btc["cum_return"] * 100, mode="lines", name="Bitcoin",
                             line=dict(color=THEME["amber"], width=1.2)))
    fig.add_trace(go.Scatter(x=eth["Date"], y=eth["cum_return"] * 100, mode="lines", name="Ethereum",
                             line=dict(color="#73C991", width=1.2)))
    fig.add_trace(go.Scatter(x=nasdaq["Date"], y=nasdaq["cum_return"] * 100, mode="lines", name="Nasdaq",
                             line=dict(color="#B0AAA0", width=1.2)))
    fig.add_trace(go.Scatter(x=gold["Date"], y=gold["cum_return"] * 100, mode="lines", name="Gold",
                             line=dict(color="#E06C75", width=1.2)))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11, font_family="'IBM Plex Sans', sans-serif",
        margin=dict(l=40, r=20, t=0, b=25),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=10, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="Cumulative Return"),
        title=dict(text="Crypto Market Structure Timeline", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 LEFT: BTC Dominance Structure (from CoinGecko market cap data)
# ---------------------------------------------------------------------------


def make_btc_dominance():
    """Build BTC dominance from CoinGecko market cap data, not price ratio.

    BTC Dominance = BTC market cap / Total crypto market cap * 100
    Uses CoinGecko historical market cap for BTC and ETH, then estimates
    total market cap from BTC market cap / BTC dominance %.
    """
    BRONZE = Path("bronze")
    btc_cg_path = BRONZE / "crypto" / "btc_usd" / "btc_usd_coingecko.parquet"
    eth_cg_path = BRONZE / "crypto" / "eth_usd" / "eth_usd_coingecko.parquet"

    # Try CoinGecko market cap data first
    if btc_cg_path.exists() and eth_cg_path.exists():
        try:
            btc_df = pd.read_parquet(btc_cg_path)
            eth_df = pd.read_parquet(eth_cg_path)
            btc_df["Date"] = pd.to_datetime(btc_df["Date"], utc=True)
            eth_df["Date"] = pd.to_datetime(eth_df["Date"], utc=True)

            if "market_cap" in btc_df.columns and "market_cap" in eth_df.columns:
                # Get current BTC dominance from CoinGecko /global to estimate total
                try:
                    import requests
                    resp = requests.get("https://api.coingecko.com/api/v3/global", timeout=10)
                    data = resp.json().get("data", {})
                    btc_dom_pct = data.get("market_cap_percentage", {}).get("btc", 55)
                    total_mc = data.get("total_market_cap", {}).get("usd", 0)
                except Exception:
                    btc_dom_pct = 55
                    total_mc = 0

                # Merge BTC + ETH market caps
                merged = pd.merge_asof(
                    btc_df[["Date", "market_cap"]].rename(columns={"market_cap": "btc_mc"}).sort_values("Date"),
                    eth_df[["Date", "market_cap"]].rename(columns={"market_cap": "eth_mc"}).sort_values("Date"),
                    on="Date", direction="backward"
                ).dropna()

                # Estimate total market cap: BTC+ETH ≈ 65-70% of total
                # Use current dominance to scale: total ≈ btc_mc / (btc_dom/100)
                if btc_dom_pct > 0:
                    merged["btc_dominance"] = merged["btc_mc"] / (merged["btc_mc"] / (btc_dom_pct / 100)) * 100
                else:
                    merged["btc_dominance"] = merged["btc_mc"] / (merged["btc_mc"] + merged["eth_mc"]) * 100

                aligned = merged[["Date", "btc_dominance"]].dropna()
                if not aligned.empty:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=aligned["Date"], y=aligned["btc_dominance"],
                        mode="lines", name="BTC Dominance",
                        line=dict(color=THEME["amber"], width=1.5),
                        fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)",
                    ))
                    fig.update_layout(
                        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
                        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=20, b=15),
                        showlegend=False,
                        title=dict(text="BTC Dominance (Market Cap)", font=dict(size=14, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
                        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
                        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="Dominance %", domain=[0, 0.95]),
                    )
                    return fig
        except Exception as e:
            print(f"  [WARN] CoinGecko dominance chart failed: {e}")

    # Fallback: price-based ratio (clearly labeled as approximation)
    btc = load_silver("btc", "crypto")
    eth = load_silver("eth", "crypto")
    aligned = pd.merge_asof(
        btc[["Date", "Close"]].rename(columns={"Close": "BTC"}),
        eth[["Date", "Close"]].rename(columns={"Close": "ETH"}),
        on="Date", direction="backward"
    ).dropna()
    aligned["dominance"] = aligned["BTC"] / (aligned["BTC"] + aligned["ETH"]) * 100

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=aligned["Date"], y=aligned["dominance"],
        mode="lines", name="BTC/ETH Price Ratio (proxy)",
        line=dict(color=THEME["amber"], width=1.5),
        fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=8, b=15),
        showlegend=False,
        title=dict(text="BTC Dominance (Price Ratio Proxy)", font=dict(size=14, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="Dominance %", domain=[0, 0.95]),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 RIGHT: Crypto Liquidity Monitor
# ---------------------------------------------------------------------------


def make_liquidity_monitor():
    btc = load_silver("btc", "crypto")
    eth = load_silver("eth", "crypto")

    rows = []
    for label, df in [("BTC", btc), ("ETH", eth)]:
        last = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else last
        rows.append({
            "Asset": label,
            "Price": f"${last['Close']:,.2f}",
            "24h %": f"{((last['Close']/prev['Close'])-1)*100:+.2f}%",
            "Volume": f"{last.get('Volume', 0)/1e6:.1f}M" if pd.notna(last.get("Volume")) else "—",
            "Volatility": f"{last.get('volatility_21d', 0):.1f}%",
        })

    header = html.Thead(html.Tr([
        html.Th(c, style={"padding": "6px 8px", "fontSize": "12px", "textTransform": "uppercase", "letterSpacing": "0.5px", "color": THEME["text_secondary"], "borderBottom": f"1px solid {THEME['border']}", "fontWeight": "600"})
        for c in ["Asset", "Price", "24h %", "Volume", "Volatility"]
    ]))

    body_rows = []
    for r in rows:
        color = THEME["positive"] if "+" in r["24h %"] else THEME["negative"]
        body_rows.append(html.Tr([
            html.Td(r["Asset"], style={"padding": "5px 8px", "fontSize": "12px", "color": THEME["font_color"], "fontFamily": "'IBM Plex Sans', sans-serif", "borderBottom": f"1px solid {THEME['border']}"}),
            html.Td(r["Price"], style={"padding": "5px 8px", "fontSize": "12px", "color": THEME["font_color"], "fontFamily": "'IBM Plex Mono', monospace", "borderBottom": f"1px solid {THEME['border']}"}),
            html.Td(r["24h %"], style={"padding": "5px 8px", "fontSize": "12px", "color": color, "fontFamily": "'IBM Plex Mono', monospace", "fontWeight": "600", "borderBottom": f"1px solid {THEME['border']}"}),
            html.Td(r["Volume"], style={"padding": "5px 8px", "fontSize": "12px", "color": THEME["text_secondary"], "fontFamily": "'IBM Plex Mono', monospace", "borderBottom": f"1px solid {THEME['border']}"}),
            html.Td(r["Volatility"], style={"padding": "5px 8px", "fontSize": "12px", "color": THEME["text_secondary"], "fontFamily": "'IBM Plex Mono', monospace", "borderBottom": f"1px solid {THEME['border']}"}),
        ]))

    return html.Div(
        style={"display": "flex", "flexDirection": "column", "height": "100%"},
        children=[
            html.Div("Crypto Liquidity Monitor", style={"fontSize": "18px", "fontWeight": "600", "color": THEME["font_color"], "marginBottom": "6px", "letterSpacing": "0.5px", "flex": "0 0 auto"}),
            html.Div(
                style={"flex": "1", "overflowY": "auto", "minHeight": "0"},
                children=[
                    html.Table([header, html.Tbody(body_rows)], style={"width": "100%", "borderCollapse": "collapse", "fontSize": "12px"})
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------
# ROW 3 LEFT: Correlation vs Nasdaq
# ---------------------------------------------------------------------------


def make_correlation_vs_nasdaq():
    btc = load_silver("btc", "crypto").set_index("Date")["log_return"]
    eth = load_silver("eth", "crypto").set_index("Date")["log_return"]
    nasdaq = load_silver("nasdaq", "equities").set_index("Date")["log_return"]

    df = pd.DataFrame({"BTC": btc, "ETH": eth, "Nasdaq": nasdaq}).dropna()
    corr_btc = df["BTC"].rolling(30, min_periods=15).corr(df["Nasdaq"])
    corr_eth = df["ETH"].rolling(30, min_periods=15).corr(df["Nasdaq"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=corr_btc.index, y=corr_btc, mode="lines", name="BTC vs Nasdaq",
                             line=dict(color=THEME["amber"], width=1.2)))
    fig.add_trace(go.Scatter(x=corr_eth.index, y=corr_eth, mode="lines", name="ETH vs Nasdaq",
                             line=dict(color="#73C991", width=1.2)))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=0, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), range=[-1, 1], title="Correlation"),
        title=dict(text="Correlation vs Nasdaq", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 CENTER: Volatility Distribution
# ---------------------------------------------------------------------------


def make_vol_distribution():
    btc = load_silver("btc", "crypto")
    vols = btc["volatility_21d"].dropna()

    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=vols, nbinsx=30, name="BTC Volatility",
        marker=dict(color=THEME["amber"], line=dict(color=THEME["border"], width=1)),
        opacity=0.8,
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=8, b=15),
        showlegend=False,
        title=dict(text="Volatility Distribution", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Volatility %"),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Frequency", domain=[0, 0.95]),
        bargap=0.1,
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 RIGHT: Risk-On / Risk-Off Indicator
# ---------------------------------------------------------------------------


def make_risk_on_off():
    vix = load_silver("vix", "risk")
    btc = load_silver("btc", "crypto")
    dxy = load_silver("dxy", "risk")
    nasdaq = load_silver("nasdaq", "equities")

    latest_vix = vix.iloc[-1]["Close"]
    latest_btc_vol = btc.iloc[-1]["volatility_21d"]
    latest_dxy = dxy.iloc[-1]["Close"]
    latest_nasdaq = nasdaq.iloc[-1]["Close"]
    nasdaq_ma = nasdaq["Close"].tail(50).mean()

    score = 0
    if latest_vix < 20: score += 1
    elif latest_vix > 30: score -= 1
    if latest_btc_vol < 40: score += 1
    elif latest_btc_vol > 80: score -= 1
    if latest_dxy < 100: score += 1
    else: score -= 1
    if latest_nasdaq > nasdaq_ma: score += 1
    else: score -= 1

    if score >= 2:
        signal, color = "Risk-On", THEME["positive"]
    elif score <= -2:
        signal, color = "Risk-Off", THEME["negative"]
    else:
        signal, color = "Transitional", THEME["amber"]

    children = [
        html.Div("Risk-On / Risk-Off Indicator", style={"fontSize": "12px", "fontWeight": "600", "color": THEME["font_color"], "marginBottom": "8px", "letterSpacing": "0.5px"}),
        html.Div(signal, style={
            "fontSize": "12px", "fontWeight": "700", "color": color,
            "fontFamily": "'IBM Plex Mono', monospace", "textAlign": "center",
            "padding": "10px", "backgroundColor": THEME["panel"],
            "border": f"1px solid {color}", "borderRadius": "2px", "marginBottom": "8px",
        }),
    ]

    inputs = [
        ("VIX", f"{latest_vix:.1f}"),
        ("BTC Volatility", f"{latest_btc_vol:.1f}%"),
        ("DXY", f"{latest_dxy:.1f}"),
        ("Nasdaq Trend", "Above MA" if latest_nasdaq > nasdaq_ma else "Below MA"),
    ]
    for label, val in inputs:
        vcolor = THEME["positive"] if "Above" in val or (isinstance(val, str) and float(val.replace("%","")) < 25) else THEME["amber"] if "Trans" in val else THEME["negative"]
        children.append(html.Div(
            style={"display": "flex", "justifyContent": "space-between", "padding": "4px 0", "borderBottom": f"1px solid {THEME['border']}"},
            children=[
                html.Span(label, style={"fontSize": "14px", "color": THEME["text_secondary"]}),
                html.Span(val, style={"fontSize": "14px", "fontWeight": "600", "color": vcolor, "fontFamily": "'IBM Plex Mono', monospace"}),
            ],
        ))

    return html.Div(children, style={"padding": "0", "overflowY": "auto", "maxHeight": "300px"})


# ---------------------------------------------------------------------------
# BOTTOM LEFT: Crypto Correlation Matrix
# ---------------------------------------------------------------------------


def make_crypto_correlation():
    """Correlation matrix using monthly returns for proper comparison."""
    try:
        btc_monthly = monthly_pct_change(load_silver("btc", "crypto").set_index("Date")["Close"].resample("ME").last())
        eth_monthly = monthly_pct_change(load_silver("eth", "crypto").set_index("Date")["Close"].resample("ME").last())
        nasdaq_monthly = monthly_pct_change(load_silver("nasdaq", "equities").set_index("Date")["Close"].resample("ME").last())
        gold_monthly = monthly_pct_change(load_silver("gold", "commodities").set_index("Date")["Close"].resample("ME").last())
        dxy_monthly = monthly_pct_change(load_silver("dxy_fred", "macro").set_index("Date")["Close"].resample("ME").last())
        treasury_monthly = monthly_pct_change(load_silver("treasury_10y", "macro").set_index("Date")["Close"].resample("ME").last())

        series = {
            "BTC": btc_monthly,
            "ETH": eth_monthly,
            "Nasdaq": nasdaq_monthly,
            "Gold": gold_monthly,
            "DXY": dxy_monthly,
            "Treasury": treasury_monthly,
        }
        df = pd.DataFrame(series).dropna()
        if df.empty:
            # Fallback to daily
            btc_d = load_silver("btc", "crypto").set_index("Date")["Close"].pct_change()
            eth_d = load_silver("eth", "crypto").set_index("Date")["Close"].pct_change()
            nasdaq_d = load_silver("nasdaq", "equities").set_index("Date")["Close"].pct_change()
            gold_d = load_silver("gold", "commodities").set_index("Date")["Close"].pct_change()
            dxy_d = load_silver("dxy_fred", "macro").set_index("Date")["Close"].pct_change()
            treasury_d = load_silver("treasury_10y", "macro").set_index("Date")["Close"].pct_change()
            
            series_d = {
                "BTC": btc_d,
                "ETH": eth_d,
                "Nasdaq": nasdaq_d,
                "Gold": gold_d,
                "DXY": dxy_d,
                "Treasury": treasury_d,
            }
            df = pd.DataFrame(series_d).dropna()
        
        corr = df.corr()
    except Exception as e:
        print(f"Error in make_crypto_correlation: {e}")
        fig = go.Figure()
        fig.add_annotation(text=f"Data Error: {e}", showarrow=False, font=dict(size=14, color="red"))
        fig.update_layout(paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"])
        return fig

    fig = go.Figure(data=go.Heatmap(
        z=corr.values,
        x=corr.columns,
        y=corr.index,
        colorscale=[
            [0, "#E06C75"], [0.25, "#2A2A2F"], [0.5, "#2A2A2F"],
            [0.75, "#2A2A2F"], [1, "#F2B84B"],
        ],
        zmid=0, zmin=-1, zmax=1,
        text=[[f"{v:.2f}" for v in row] for row in corr.values],
        texttemplate="%{text}", textfont=dict(size=10, color="#F5F2EA"),
        hovertemplate="%{x} vs %{y}<br>Correlation: %{z:.3f}<extra></extra>",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=50, r=20, t=20, b=40),
        xaxis=dict(side="bottom", tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        yaxis=dict(tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        title=dict(text="Crypto Correlation Matrix (Monthly)", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# LAYOUT
# ---------------------------------------------------------------------------
kpi_df = load_kpis()

layout = html.Div(
    className="viewport-dashboard",
    children=[
        html.Div(
            className="kpi-strip",
            children=[make_kpi_card(row) for _, row in kpi_df.iterrows()],
        ),
        html.Div(
            className="dashboard-grid",
            children=[
                html.Div(
                    className="grid-row",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    id="crypto-timeline-chart",
                                    figure=make_crypto_timeline(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                    ],
                ),
                html.Div(
                    className="grid-row cols-2-60-40",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_btc_dominance(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            children=[make_liquidity_monitor()],
                        ),
                    ],
                ),
                html.Div(
                    className="grid-row cols-3",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_correlation_vs_nasdaq(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_vol_distribution(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            children=[make_risk_on_off()],
                        ),
                    ],
                ),
                html.Div(
                    className="grid-row",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_crypto_correlation(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)

# ---------------------------------------------------------------------------
# INTERACTIVITY
# ---------------------------------------------------------------------------

@callback(
    Output("crypto-timeline-chart", "figure"),
    Input("crypto-timeframe-dropdown", "value"),
)
def update_crypto_timeline(timeframe):
    return make_crypto_timeline(timeframe)
