"""
pages/macro.py
Dashboard 03 — Macroeconomic Intelligence
Graphite Amber Bloomberg Edition
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html, callback, Input, Output

from pages._shared import (
    THEME, GOLD, SILVER, load_silver, load_kpis as _load_kpis, filter_by_timeframe,
    make_sparkline, make_kpi_card as _make_kpi_card, monthly_pct_change,
)

MACRO_SIGNAL_COLORS = {
    "Tightening": THEME["negative"], "Easing": THEME["positive"], "Neutral": THEME["amber"],
    "Low": THEME["positive"], "Moderate": THEME["amber"], "High": THEME["negative"], "Extreme": "#FF4444",
    "Contraction": THEME["negative"], "Slow": THEME["amber"], "Expansion": THEME["positive"],
    "Rising": THEME["negative"], "Falling": THEME["positive"],
    "Strong": THEME["positive"], "Weak": THEME["negative"],
}


def load_kpis():
    return _load_kpis("D03_Macro")


def make_kpi_card(row):
    return _make_kpi_card(row, signal_color_map=MACRO_SIGNAL_COLORS)


def merge_macro_to_daily(macro_df, daily_df, macro_col="Close"):
    """Merge native-frequency macro data to daily data using merge_asof."""
    macro_sorted = macro_df[["Date", macro_col]].sort_values("Date").rename(columns={macro_col: f"macro_{macro_col}"})
    daily_sorted = daily_df.sort_values("Date")
    return pd.merge_asof(daily_sorted, macro_sorted, on="Date", direction="backward")


# ---------------------------------------------------------------------------
# ROW 1: Central Bank Policy Timeline
# ---------------------------------------------------------------------------


def make_policy_timeline(timeframe="1Y"):
    fed = filter_by_timeframe(load_silver("fed_funds", "macro"), timeframe)
    cpi = filter_by_timeframe(load_silver("cpi", "macro"), timeframe)
    t10 = filter_by_timeframe(load_silver("treasury_10y", "macro"), timeframe)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=fed["Date"], y=fed["Close"], mode="lines+markers", name="Federal Funds Rate",
        line=dict(color=THEME["amber"], width=1.5), yaxis="y1",
        marker=dict(size=3, color=THEME["amber"]),
    ))
    # CPI YoY calculated from native monthly data
    cpi_yoy = cpi["Close"].pct_change(periods=12) * 100
    fig.add_trace(go.Scatter(
        x=cpi["Date"], y=cpi_yoy, mode="lines+markers", name="CPI YoY",
        line=dict(color="#B0AAA0", width=1), yaxis="y1",
        marker=dict(size=3, color="#B0AAA0"),
    ))
    fig.add_trace(go.Scatter(
        x=t10["Date"], y=t10["Close"], mode="lines", name="Treasury 10Y",
        line=dict(color="#73C991", width=1, dash="dash"), yaxis="y2",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11, font_family="'IBM Plex Sans', sans-serif",
        margin=dict(l=40, r=50, t=0, b=25),
        legend=dict(orientation="v", yanchor="top", y=0.95, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(
            gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]), title="%",
            ticksuffix="%", titlefont=dict(size=10, color=THEME["text_secondary"]),
        ),
        yaxis2=dict(
            overlaying="y", side="right", showgrid=False,
            tickfont=dict(size=12, color=THEME["text_secondary"]), title="Treasury Yield %",
            titlefont=dict(size=10, color=THEME["text_secondary"]), ticksuffix="%",
        ),
        title=dict(text="Central Bank Policy Timeline", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 LEFT: Yield Curve Structure
# ---------------------------------------------------------------------------


def make_yield_curve():
    """Build yield curve from real FRED treasury yields (2Y, 3Y, 5Y, 7Y, 10Y)."""
    treasury_data = {}

    for name, label in [("treasury_2y", 2), ("treasury_3y", 3), ("treasury_5y", 5),
                         ("treasury_7y", 7), ("treasury_10y", 10)]:
        try:
            df = load_silver(name, "macro")
            df["Close"] = df["Close"].ffill()
            df = df.dropna(subset=["Close"])
            if not df.empty:
                treasury_data[label] = df["Close"].iloc[-1]
        except (FileNotFoundError, Exception):
            continue

    # Fallback to Yahoo proxies if FRED data unavailable
    if len(treasury_data) < 3:
        try:
            t10 = load_silver("treasury_10y_proxy", "macro")
            t5 = load_silver("treasury_5y_proxy", "macro")
            treasury_data[10] = t10["Close"].iloc[-1]
            treasury_data[5] = t5["Close"].iloc[-1]
        except (FileNotFoundError, Exception):
            pass

    if len(treasury_data) < 2:
        # Minimal fallback
        treasury_data = {2: 4.5, 10: 4.2}

    maturities = sorted(treasury_data.keys())
    yields = [treasury_data[m] for m in maturities]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=maturities, y=yields, mode="lines+markers", name="Yield Curve",
        line=dict(color=THEME["amber"], width=2),
        marker=dict(size=6, color=THEME["amber"]),
        fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)",
    ))

    # Check for inversion
    if len(maturities) >= 2 and yields[-1] < yields[0]:
        fig.add_vrect(
            x0=maturities[0], x1=maturities[-1],
            fillcolor="rgba(224, 108, 117, 0.15)", line_width=0,
            annotation_text="Inversion Zone", annotation_position="top left",
            annotation_font=dict(size=9, color=THEME["negative"]),
        )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=40, r=20, t=20, b=25),
        showlegend=False,
        title=dict(text="Yield Curve Structure", font=dict(size=14, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Maturity (Years)"),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="Yield %"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 RIGHT: Inflation by Region
# ---------------------------------------------------------------------------


def make_inflation_by_region():
    """Show US CPI YoY with note that regional data requires additional sources."""
    cpi = load_silver("cpi", "macro")
    if len(cpi) >= 13:
        us_yoy = (cpi["Close"].iloc[-1] / cpi["Close"].iloc[-13] - 1) * 100
    else:
        us_yoy = cpi.get("yoy_change", pd.Series([np.nan])).iloc[-1]
        if pd.isna(us_yoy):
            us_yoy = 0.0

    # Only show US data — regional data requires OECD/IMF sources
    regions = ["United States"]
    values = [us_yoy]
    colors = [THEME["amber"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=regions, y=values,
        marker=dict(color=colors, line=dict(color=THEME["border"], width=1)),
        text=[f"{v:.1f}%" for v in values], textposition="inside", insidetextanchor="middle",
        textfont=dict(size=10, color=THEME["font_color"]),
        hovertemplate="%{x}: %{y:.2f}%<extra></extra>",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=20, t=20, b=25),
        showlegend=False,
        title=dict(text="US Inflation Rate (CPI YoY)", font=dict(size=14, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=False, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="YoY %", domain=[0.12, 1]),
        bargap=0.4,
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 LEFT: GDP Trend Monitor
# ---------------------------------------------------------------------------


def make_gdp_trend():
    gdp = load_silver("gdp", "macro")
    gdp["growth"] = gdp["Close"].pct_change() * 4 * 100

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=gdp["Date"], y=gdp["growth"], mode="lines", name="GDP Growth",
        line=dict(color=THEME["amber"], width=1.5),
        fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=0, b=15),
        showlegend=False,
        title=dict(text="GDP Trend Monitor", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="QoQ Ann. %"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 CENTER: Employment Stability
# ---------------------------------------------------------------------------


def make_employment_stability():
    unemp = load_silver("unemployment", "macro")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=unemp["Date"], y=unemp["Close"], mode="lines", name="Unemployment",
        line=dict(color=THEME["amber"], width=1.5),
        fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=20, b=15),
        showlegend=False,
        title=dict(text="Employment Stability", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%", title="Rate %", domain=[0, 0.95]),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 RIGHT: Interest Rates vs Equity Market
# ---------------------------------------------------------------------------


def make_rates_vs_equity():
    """Compare Fed Funds rate changes with equity returns (normalized)."""
    fed = load_silver("fed_funds", "macro")
    sp500 = load_silver("sp500", "equities")
    nasdaq = load_silver("nasdaq", "equities")

    fig = go.Figure()
    # Fed Funds on left axis
    fig.add_trace(go.Scatter(
        x=fed["Date"], y=fed["Close"], mode="lines+markers", name="Fed Funds",
        line=dict(color=THEME["amber"], width=1.5), yaxis="y1",
        marker=dict(size=3, color=THEME["amber"]),
    ))
    # Equity cumulative returns on right axis (normalized to 0 at start)
    sp500_norm = (sp500["Close"] / sp500["Close"].iloc[0] - 1) * 100
    nasdaq_norm = (nasdaq["Close"] / nasdaq["Close"].iloc[0] - 1) * 100
    fig.add_trace(go.Scatter(
        x=sp500["Date"], y=sp500_norm, mode="lines", name="S&P500 Return",
        line=dict(color="#B0AAA0", width=1), yaxis="y2",
    ))
    fig.add_trace(go.Scatter(
        x=nasdaq["Date"], y=nasdaq_norm, mode="lines", name="Nasdaq Return",
        line=dict(color="#73C991", width=1), yaxis="y2",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=40, r=50, t=20, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Rate %", ticksuffix="%", domain=[0, 0.95]),
        yaxis2=dict(overlaying="y", side="right", showgrid=False, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Cumulative Return %", ticksuffix="%", domain=[0, 0.95]),
        title=dict(text="Interest Rates vs Equity Returns", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM LEFT: Macro Correlation Matrix
# ---------------------------------------------------------------------------


def make_macro_correlation():
    """Correlation matrix using monthly returns for all series."""
    try:
        sp500 = monthly_pct_change(load_silver("sp500", "equities").set_index("Date")["Close"].resample("ME").last())
        cpi = monthly_pct_change(load_silver("cpi", "macro").set_index("Date")["Close"].resample("ME").last())
        fed = monthly_pct_change(load_silver("fed_funds", "macro").set_index("Date")["Close"].resample("ME").last())
        gdp = monthly_pct_change(load_silver("gdp", "macro").set_index("Date")["Close"].resample("ME").last())
        unemp = monthly_pct_change(load_silver("unemployment", "macro").set_index("Date")["Close"].resample("ME").last())
        dxy = monthly_pct_change(load_silver("dxy_fred", "macro").set_index("Date")["Close"].resample("ME").last())

        macro_series = {
            "Inflation": cpi,
            "Interest Rates": fed,
            "GDP": gdp,
            "Unemployment": unemp,
            "DXY": dxy,
            "S&P500": sp500,
        }

        df_ret = pd.DataFrame(macro_series).dropna()
        if df_ret.empty:
            # Fallback to daily returns if monthly are empty
            sp500_d = load_silver("sp500", "equities").set_index("Date")["Close"].pct_change()
            cpi_d = load_silver("cpi", "macro").set_index("Date")["Close"].pct_change()
            fed_d = load_silver("fed_funds", "macro").set_index("Date")["Close"].pct_change()
            gdp_d = load_silver("gdp", "macro").set_index("Date")["Close"].pct_change()
            unemp_d = load_silver("unemployment", "macro").set_index("Date")["Close"].pct_change()
            dxy_d = load_silver("dxy_fred", "macro").set_index("Date")["Close"].pct_change()
            
            macro_series_d = {
                "Inflation": cpi_d,
                "Interest Rates": fed_d,
                "GDP": gdp_d,
                "Unemployment": unemp_d,
                "DXY": dxy_d,
                "S&P500": sp500_d,
            }
            df_ret = pd.DataFrame(macro_series_d).dropna()
        
        corr = df_ret.corr()
    except Exception as e:
        print(f"Error in make_macro_correlation: {e}")
        # Return empty figure with error message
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
        margin=dict(l=60, r=20, t=20, b=40),
        xaxis=dict(side="bottom", tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        yaxis=dict(tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        title=dict(text="Macro Correlation Matrix (Monthly)", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM RIGHT: Economic Regime Indicator
# ---------------------------------------------------------------------------


def make_regime_indicator():
    regime = pd.read_parquet(GOLD / "macro_regime.parquet")
    latest = regime.iloc[-1]

    regimes = ["Expansion", "Slowdown", "Stagflation", "Recession", "Recovery"]
    regime_colors = {
        "Expansion": THEME["positive"], "Slowdown": THEME["amber"],
        "Stagflation": "#FF4444", "Recession": THEME["negative"], "Recovery": THEME["positive"],
    }

    children = [
        html.Div("Economic Regime Indicator", style={"fontSize": "12px", "fontWeight": "600", "color": THEME["font_color"], "marginBottom": "8px", "letterSpacing": "0.5px"}),
    ]

    for r in regimes:
        is_active = latest.get("regime", "Transitional") == r
        color = regime_colors.get(r, THEME["text_secondary"])
        bg = f"rgba(115, 201, 145, 0.1)" if is_active else "transparent"
        border = f"1px solid {color}" if is_active else f"1px solid {THEME['border']}"
        children.append(html.Div(
            style={
                "display": "flex", "justifyContent": "space-between", "alignItems": "center",
                "padding": "4px 8px", "marginBottom": "3px", "borderRadius": "2px",
                "backgroundColor": bg, "border": border,
            },
            children=[
                html.Span(r, style={"fontSize": "14px", "fontWeight": "600", "color": color if is_active else THEME["text_secondary"]}),
                html.Span("●" if is_active else "", style={"fontSize": "8px", "color": color}),
            ],
        ))

    children.append(html.Div("Inputs", style={"fontSize": "14px", "fontWeight": "600", "color": THEME["text_secondary"], "marginTop": "6px", "marginBottom": "4px", "textTransform": "uppercase", "letterSpacing": "0.5px"}))
    inputs = [
        ("Inflation", latest.get("inflation_regime", "Unknown")),
        ("GDP Growth", latest.get("regime", "Unknown")),
        ("Unemployment", latest.get("regime", "Unknown")),
        ("Interest Rates", latest.get("liquidity_regime", "Unknown")),
        ("Yield Curve", latest.get("risk_regime", "Unknown")),
    ]
    for label, val in inputs:
        children.append(html.Div(
            style={"display": "flex", "justifyContent": "space-between", "padding": "3px 0", "borderBottom": f"1px solid {THEME['border']}"},
            children=[
                html.Span(label, style={"fontSize": "12px", "color": THEME["text_secondary"]}),
                html.Span(str(val), style={"fontSize": "12px", "fontWeight": "500", "color": THEME["font_color"], "fontFamily": "'IBM Plex Mono', monospace"}),
            ],
        ))

    return html.Div(children, className="regime-container")


# ---------------------------------------------------------------------------
# LAYOUT
# ---------------------------------------------------------------------------
kpi_df = load_kpis()

layout = html.Div(
    className="viewport-dashboard",
    children=[
        html.Div(
            className="kpi-strip-7",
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
                                    id="macro-policy-chart",
                                    figure=make_policy_timeline(),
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
                                    figure=make_yield_curve(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_inflation_by_region(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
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
                                    figure=make_gdp_trend(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_employment_stability(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_rates_vs_equity(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                    ],
                ),
                html.Div(
                    className="grid-row cols-2-67-33",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_macro_correlation(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            children=[make_regime_indicator()],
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
    Output("macro-policy-chart", "figure"),
    Input("macro-timeframe-dropdown", "value"),
)
def update_policy_timeline(timeframe):
    return make_policy_timeline(timeframe)
