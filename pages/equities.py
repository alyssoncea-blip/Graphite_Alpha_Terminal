"""
pages/equities.py
Dashboard 02 — Equities Intelligence
Graphite Amber Bloomberg Edition
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html, callback, Input, Output

from pages._shared import (
    THEME, GOLD, SILVER, load_silver, load_kpis as _load_kpis, filter_by_timeframe,
    make_sparkline, make_kpi_card as _make_kpi_card,
    EQUITIES_TIMEFRAME_MAP,
)

EQUITIES_SIGNAL_COLORS = {
    "Leadership": THEME["positive"], "Weakness": THEME["negative"],
    "Healthy": THEME["positive"], "Liquid": THEME["positive"], "Thin": THEME["amber"],
    "Shallow": THEME["positive"], "Moderate": THEME["amber"], "Deep": THEME["negative"], "Crash": "#FF4444",
    "Stable": THEME["positive"], "Elevated": THEME["amber"], "High": THEME["negative"], "Extreme": "#FF4444",
}


def load_kpis():
    return _load_kpis("D02_Equities")


def make_kpi_card(row):
    return _make_kpi_card(row, signal_color_map=EQUITIES_SIGNAL_COLORS)


STOCKS = {
    "AAPL": ("aapl", "equities"),
    "NVDA": ("nvda", "equities"),
    "MSFT": ("msft", "equities"),
    "TSLA": ("tsla", "equities"),
    "AMZN": ("amzn", "equities"),
}


# ---------------------------------------------------------------------------
# ROW 1: Institutional Equity Performance Chart
# ---------------------------------------------------------------------------


def make_equity_performance_chart(timeframe="1Y"):
    colors = {
        "AAPL": "#F2B84B", "NVDA": "#73C991", "MSFT": "#E06C75",
        "TSLA": "#B0AAA0", "AMZN": "#8884d8",
    }
    fig = go.Figure()
    for label, (name, cat) in STOCKS.items():
        df = filter_by_timeframe(load_silver(name, cat), timeframe, mapping=EQUITIES_TIMEFRAME_MAP)
        fig.add_trace(go.Scatter(
            x=df["Date"], y=df["cum_return"] * 100,
            mode="lines", name=label, line=dict(color=colors[label], width=1.2),
        ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11, font_family="'IBM Plex Sans', sans-serif",
        margin=dict(l=35, r=15, t=0, b=25),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=10, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%",
                   title=dict(text="Normalized Performance", font=dict(size=10, color=THEME["text_secondary"]))),
        title=dict(text="Institutional Equity Performance Chart", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 LEFT: Candlestick Analysis (AAPL default)
# ---------------------------------------------------------------------------


def make_candlestick_chart(ticker="AAPL", timeframe="3M"):
    name, cat = STOCKS.get(ticker, ("aapl", "equities"))
    df = filter_by_timeframe(load_silver(name, cat), timeframe, mapping=EQUITIES_TIMEFRAME_MAP)
    if len(df) > 120:
        df = df.tail(120)

    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=df["Date"],
        open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
        name="AAPL",
        increasing_line_color=THEME["positive"], decreasing_line_color=THEME["negative"],
        increasing_fillcolor=THEME["positive"], decreasing_fillcolor=THEME["negative"],
    ))
    fig.add_trace(go.Scatter(
        x=df["Date"], y=df["sma_20"], mode="lines", name="MA20",
        line=dict(color=THEME["amber"], width=1),
    ))
    fig.add_trace(go.Scatter(
        x=df["Date"], y=df["sma_50"], mode="lines", name="MA50",
        line=dict(color="#B0AAA0", width=1, dash="dash"),
    ))
    fig.add_trace(go.Bar(
        x=df["Date"], y=df["Volume"] / 1e6, name="Volume",
        marker_color=[THEME["positive"] if c >= o else THEME["negative"] for c, o in zip(df["Close"], df["Open"])],
        opacity=0.3, yaxis="y2",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=40, r=20, t=0, b=25),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   rangeslider=dict(visible=False), tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"]), title="Price (USD)"),
        yaxis2=dict(overlaying="y", side="right", showgrid=False, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Vol (M)"),
        title=dict(text=f"Candlestick Analysis — {ticker}", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 RIGHT: Global Filters Panel
# ---------------------------------------------------------------------------

DROPDOWN_STYLE = {
    "backgroundColor": THEME["panel"],
    "border": f"1px solid {THEME['border']}",
    "color": THEME["font_color"],
    "fontSize": "12px",
    "fontFamily": "'IBM Plex Sans', sans-serif",
}


def make_global_filters():
    children = [html.Div("Global Filters", style={"fontSize": "14px", "fontWeight": "600", "color": THEME["font_color"], "marginBottom": "8px", "letterSpacing": "0.5px"})]

    children.append(html.Div([
        html.Div("Ticker", style={"fontSize": "12px", "color": THEME["text_secondary"], "textTransform": "uppercase", "letterSpacing": "0.5px", "marginBottom": "3px"}),
        dcc.Dropdown(
            id="eq-ticker-dropdown",
            options=[{"label": t, "value": t} for t in STOCKS.keys()],
            value="AAPL",
            clearable=False,
            style=DROPDOWN_STYLE,
        ),
    ], style={"marginBottom": "6px"}))

    return html.Div(children, style={"padding": "0", "overflowY": "auto", "height": "100%"})


# ---------------------------------------------------------------------------
# ROW 3 LEFT: Volume Profile
# ---------------------------------------------------------------------------


def make_volume_profile(ticker="AAPL"):
    name, cat = STOCKS.get(ticker, ("aapl", "equities"))
    df = load_silver(name, cat)
    bins = pd.cut(df["Close"], bins=20)
    profile = df.groupby(bins, observed=False)["Volume"].sum().reset_index()
    profile["Close"] = profile["Close"].apply(lambda x: x.mid)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=profile["Volume"] / 1e6, y=profile["Close"], orientation="h",
        marker=dict(color=THEME["amber"], line=dict(color=THEME["border"], width=0.5)),
        hovertemplate="Price: $%{y:.2f}<br>Volume: %{x:.1f}M<extra></extra>",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=50, r=10, t=1, b=15),
        showlegend=False,
        title=dict(text="Volume Profile", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Volume (M)"),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=False, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Price", domain=[0, 0.68]),
        bargap=0.1,
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 CENTER: Sector Momentum (Real ETF Data)
# ---------------------------------------------------------------------------


def make_sector_momentum():
    """Compute sector momentum from real sector ETF data."""
    sector_map = {
        "Technology": ("sector_technology", "sectors"),
        "Energy": ("sector_energy", "sectors"),
        "Financials": ("sector_financials", "sectors"),
        "Healthcare": ("sector_healthcare", "sectors"),
        "Industrials": ("sector_industrials", "sectors"),
        "Staples": ("sector_consumer_staples", "sectors"),
        "Discr.": ("sector_consumer_discretionary", "sectors"),
        "Utilities": ("sector_utilities", "sectors"),
        "Real Est.": ("sector_real_estate", "sectors"),
        "Materials": ("sector_materials", "sectors"),
    }

    sectors = []
    momentum = []
    colors = []

    for label, (name, cat) in sector_map.items():
        try:
            df = load_silver(name, cat)
            if df.empty or len(df) < 63:
                continue
            mom = ((df["Close"].iloc[-1] / df["Close"].iloc[-63]) - 1) * 100
            sectors.append(label)
            momentum.append(round(mom, 1))
            colors.append(THEME["amber"] if mom > 5 else THEME["positive"] if mom > 0 else THEME["negative"])
        except (FileNotFoundError, IndexError):
            continue

    if not sectors:
        sectors = ["Technology", "Energy", "Financials"]
        momentum = [0, 0, 0]
        colors = [THEME["text_secondary"]] * 3

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=momentum, y=sectors, orientation="h",
        marker=dict(color=colors, line=dict(color=THEME["border"], width=1)),
        text=[f"{m:+.1f}%" for m in momentum], textposition="outside",
        textfont=dict(size=10, color=THEME["font_color"]),
        hovertemplate="%{y}: %{x:+.1f}%<extra></extra>",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=80, r=30, t=8, b=15),
        showlegend=False,
        title=dict(text="Sector Momentum (3M)", font=dict(size=14, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Return %"),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=False, tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 0.95]),
        bargap=0.4,
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 RIGHT: Intraday Volatility Monitor
# ---------------------------------------------------------------------------


def make_intraday_vol():
    sp500 = load_silver("sp500", "equities")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=sp500["Date"], y=sp500["volatility_21d"],
        mode="lines", name="Volatility",
        line=dict(color=THEME["amber"], width=1.2),
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=25, r=10, t=0, b=15),
        showlegend=False,
        title=dict(text="Intraday Volatility Monitor", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%"),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM LEFT: Equity Correlation Matrix (5×5)
# ---------------------------------------------------------------------------


def make_equity_correlation():
    try:
        returns = {}
        for label, (name, cat) in STOCKS.items():
            df = load_silver(name, cat)
            returns[label] = df.set_index("Date")["log_return"]

        df_ret = pd.DataFrame(returns).dropna()
        if df_ret.empty or len(df_ret) < 45:
            # Fallback to simple returns if log_return is empty or insufficient
            returns_simple = {}
            for label, (name, cat) in STOCKS.items():
                df = load_silver(name, cat)
                returns_simple[label] = df.set_index("Date")["Close"].pct_change()
            df_ret = pd.DataFrame(returns_simple).dropna()
        
        corr = df_ret.rolling(90, min_periods=45).corr(pairwise=True)
        if corr.empty:
            # Fallback to simple correlation if rolling fails
            corr = df_ret.corr()
        else:
            latest = corr.loc[df_ret.index[-1]]
    except Exception as e:
        print(f"Error in make_equity_correlation: {e}")
        fig = go.Figure()
        fig.add_annotation(text=f"Data Error: {e}", showarrow=False, font=dict(size=14, color="red"))
        fig.update_layout(paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"])
        return fig

    fig = go.Figure(data=go.Heatmap(
        z=latest.values,
        x=latest.columns,
        y=latest.index,
        colorscale=[
            [0, "#E06C75"], [0.25, "#2A2A2F"], [0.5, "#2A2A2F"],
            [0.75, "#2A2A2F"], [1, "#F2B84B"],
        ],
        zmid=0, zmin=-1, zmax=1,
        text=[[f"{v:.2f}" for v in row] for row in latest.values],
        texttemplate="%{text}", textfont=dict(size=11, color="#F5F2EA"),
        hovertemplate="%{x} vs %{y}<br>Correlation: %{z:.3f}<extra></extra>",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=50, r=20, t=20, b=40),
        xaxis=dict(side="bottom", tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        yaxis=dict(tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        title=dict(text="Equity Correlation Matrix (90d)", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM RIGHT: Institutional Flow Indicator
# ---------------------------------------------------------------------------


def make_flow_indicator():
    sp500 = load_silver("sp500", "equities")
    latest = sp500.iloc[-1]
    vol_z = (latest["Volume"] - sp500["Volume"].mean()) / sp500["Volume"].std()
    mom = latest["simple_return"]
    returns = sp500["simple_return"].tail(20)
    adv = (returns > 0).sum()
    dec = (returns < 0).sum()
    breadth = adv / dec if dec > 0 else np.inf

    score = 0
    if vol_z > 1.5: score += 1
    if vol_z < -1.5: score -= 1
    if mom > 0.02: score += 1
    if mom < -0.02: score -= 1

    if score >= 2:
        signal, color = "Accumulation", THEME["positive"]
    elif score <= -2:
        signal, color = "Distribution", THEME["negative"]
    elif score > 0:
        signal, color = "Neutral", THEME["amber"]
    else:
        signal, color = "Risk Reduction", THEME["negative"]

    children = [
        html.Div("Institutional Flow Indicator", style={"fontSize": "20px", "fontWeight": "600", "color": THEME["font_color"], "marginBottom": "8px", "letterSpacing": "0.5px"}),
        html.Div(signal, style={
            "fontSize": "12px", "fontWeight": "700", "color": color,
            "fontFamily": "'IBM Plex Mono', monospace", "textAlign": "center",
            "padding": "10px", "backgroundColor": THEME["panel"],
            "border": f"1px solid {color}", "borderRadius": "2px", "marginBottom": "8px",
        }),
    ]

    inputs = [
        ("Volume Spikes", "Elevated" if vol_z > 1 else "Normal"),
        ("Momentum Accel.", "Positive" if mom > 0 else "Negative"),
        ("Breadth", "Healthy" if breadth > 1 else "Weak"),
        ("Volatility Pressure", "Elevated" if latest["volatility_21d"] > 20 else "Stable"),
    ]
    for label, val in inputs:
        vcolor = THEME["positive"] if "Pos" in val or "Healthy" in val or "Elev" in val else THEME["amber"] if "Normal" in val or "Stable" in val else THEME["negative"]
        children.append(html.Div(
            style={"display": "flex", "justifyContent": "space-between", "padding": "4px 0", "borderBottom": f"1px solid {THEME['border']}"},
            children=[
                html.Span(label, style={"fontSize": "14px", "color": THEME["text_secondary"]}),
                html.Span(val, style={"fontSize": "14px", "fontWeight": "600", "color": vcolor, "fontFamily": "'IBM Plex Mono', monospace"}),
            ],
        ))

    return html.Div(children, style={"padding": "0", "overflow-y": "auto", "max-height": "400px"})


# ---------------------------------------------------------------------------
# LAYOUT
# ---------------------------------------------------------------------------
kpi_df = load_kpis()

layout = html.Div(
    className="viewport-dashboard",
    children=[
        # KPI Strip
        html.Div(
            className="kpi-strip",
            children=[make_kpi_card(row) for _, row in kpi_df.iterrows()],
        ),
        # Dashboard Grid
        html.Div(
            className="dashboard-grid",
            children=[
                # ROW 1: Performance Chart (Full Width)
                html.Div(
                    className="grid-row",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    id="eq-performance-chart",
                                    figure=make_equity_performance_chart(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                    ],
                ),
                # ROW 2: Candlestick + Filters
                html.Div(
                    className="grid-row cols-2-60-40",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    id="eq-candlestick-chart",
                                    figure=make_candlestick_chart(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            style={"padding": "10px"},
                            children=[make_global_filters()],
                        ),
                    ],
                ),
                # ROW 3: Volume Profile + Sector Momentum + Intraday Vol
                html.Div(
                    className="grid-row cols-3",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    id="eq-volume-profile-chart",
                                    figure=make_volume_profile(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_sector_momentum(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_intraday_vol(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                    ],
                ),
                # BOTTOM: Correlation + Flow Indicator
                html.Div(
                    className="grid-row cols-2-67-33",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_equity_correlation(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            children=[make_flow_indicator()],
                        ),
                    ],
                ),
            ],
        ),
    ],
)

# ---------------------------------------------------------------------------
# INTERACTIVITY — Callbacks
# ---------------------------------------------------------------------------

@callback(
    Output("eq-candlestick-chart", "figure"),
    Output("eq-volume-profile-chart", "figure"),
    Input("eq-ticker-dropdown", "value"),
    Input("equities-timeframe-dropdown", "value"),
)
def update_candlestick_and_profile(ticker, timeframe):
    return make_candlestick_chart(ticker, timeframe), make_volume_profile(ticker)


@callback(
    Output("eq-performance-chart", "figure"),
    Input("equities-timeframe-dropdown", "value"),
)
def update_performance(timeframe):
    return make_equity_performance_chart(timeframe)
