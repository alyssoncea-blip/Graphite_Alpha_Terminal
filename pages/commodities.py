"""
pages/commodities.py
Dashboard 04 — Commodities Intelligence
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

COMMODITIES_SIGNAL_COLORS = {
    "Hedge": THEME["positive"], "Risk": THEME["negative"],
    "Inflation": THEME["negative"], "Deflation": THEME["positive"],
    "Industrial": THEME["positive"], "Monetary": THEME["amber"],
    "Stress": THEME["negative"], "Stable": THEME["positive"],
    "Effective": THEME["positive"], "Weak": THEME["negative"],
}


def load_kpis():
    return _load_kpis("D04_Commodities")


def make_kpi_card(row):
    return _make_kpi_card(row, signal_color_map=COMMODITIES_SIGNAL_COLORS)


# ---------------------------------------------------------------------------
# ROW 1: Commodity Supercycle Timeline
# ---------------------------------------------------------------------------


def make_supercycle_timeline(timeframe="1Y"):
    gold = filter_by_timeframe(load_silver("gold", "commodities"), timeframe)
    oil = filter_by_timeframe(load_silver("oil", "commodities"), timeframe)
    silver = filter_by_timeframe(load_silver("silver", "commodities"), timeframe)
    gas = filter_by_timeframe(load_silver("gas", "commodities"), timeframe)

    fig = go.Figure()
    # Use cumulative returns so all assets are comparable on same scale
    for label, df, color in [
        ("Gold", gold, THEME["amber"]),
        ("Oil", oil, "#E06C75"),
        ("Silver", silver, "#B0AAA0"),
        ("Natural Gas", gas, "#73C991"),
    ]:
        if not df.empty:
            fig.add_trace(go.Scatter(
                x=df["Date"], y=df["cum_return"] * 100, mode="lines", name=label,
                line=dict(color=color, width=1.2),
            ))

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
        title=dict(text="Commodity Supercycle Timeline", font=dict(size=14, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 LEFT: Energy Market Structure
# ---------------------------------------------------------------------------


def make_energy_structure():
    oil = load_silver("oil", "commodities")
    gas = load_silver("gas", "commodities")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=oil["Date"], y=oil["Close"], mode="lines", name="Oil",
                             line=dict(color=THEME["amber"], width=1.2)))
    fig.add_trace(go.Scatter(x=gas["Date"], y=gas["Close"], mode="lines", name="Natural Gas",
                             line=dict(color="#73C991", width=1.2)))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=40, r=20, t=0, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Price (USD)"),
        title=dict(text="Energy Market Structure", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 RIGHT: Precious Metals Strength
# ---------------------------------------------------------------------------


def make_precious_metals():
    gold = load_silver("gold", "commodities")
    silver = load_silver("silver", "commodities")
    gold["ratio"] = gold["Close"] / silver["Close"]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=gold["Date"], y=gold["Close"], mode="lines", name="Gold",
                             line=dict(color=THEME["amber"], width=1.2), yaxis="y1"))
    fig.add_trace(go.Scatter(x=silver["Date"], y=silver["Close"], mode="lines", name="Silver",
                             line=dict(color="#B0AAA0", width=1.2), yaxis="y1"))
    fig.add_trace(go.Scatter(x=gold["Date"], y=gold["ratio"], mode="lines", name="Gold/Silver Ratio",
                             line=dict(color="#E06C75", width=1, dash="dash"), yaxis="y2"))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=40, r=50, t=0, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=10, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], linecolor=THEME["gridcolor"], showgrid=True,
                   tickfont=dict(size=12, color=THEME["text_secondary"]), title="Price (USD)"),
        title=dict(text="Precious Metals Strength", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 LEFT: Commodity Correlation Monitor
# ---------------------------------------------------------------------------


def make_commodity_correlation():
    """Rolling correlation using monthly data for CPI."""
    try:
        oil = load_silver("oil", "commodities").set_index("Date")["log_return"]
        gold = load_silver("gold", "commodities").set_index("Date")["log_return"]
        oil_monthly = monthly_pct_change(load_silver("oil", "commodities").set_index("Date")["Close"].resample("ME").last())
        gold_monthly = monthly_pct_change(load_silver("gold", "commodities").set_index("Date")["Close"].resample("ME").last())
        cpi_monthly = monthly_pct_change(load_silver("cpi", "macro").set_index("Date")["Close"].resample("ME").last())
        dxy_monthly = monthly_pct_change(load_silver("dxy_fred", "macro").set_index("Date")["Close"].resample("ME").last())

        # Rolling correlations (monthly, 12-month window)
        oil_cpi_corr = oil_monthly.rolling(12, min_periods=6).corr(cpi_monthly)
        gold_dxy_corr = gold_monthly.rolling(12, min_periods=6).corr(dxy_monthly)

        if oil_cpi_corr.dropna().empty and gold_dxy_corr.dropna().empty:
            # Fallback to simple correlation
            oil_cpi_corr = oil_monthly.corr(cpi_monthly)
            gold_dxy_corr = gold_monthly.corr(dxy_monthly)
            # Create simple time series with constant value for display
            dates = oil_monthly.index
            oil_cpi_corr = pd.Series([oil_cpi_corr] * len(dates), index=dates)
            gold_dxy_corr = pd.Series([gold_dxy_corr] * len(dates), index=dates)
    except Exception as e:
        print(f"Error in make_commodity_correlation: {e}")
        fig = go.Figure()
        fig.add_annotation(text=f"Data Error: {e}", showarrow=False, font=dict(size=14, color="red"))
        fig.update_layout(paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"])
        return fig

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=oil_cpi_corr.dropna().index, y=oil_cpi_corr.dropna(), mode="lines", name="Oil vs CPI",
                              line=dict(color=THEME["amber"], width=1.2)))
    fig.add_trace(go.Scatter(x=gold_dxy_corr.dropna().index, y=gold_dxy_corr.dropna(), mode="lines", name="Gold vs DXY",
                              line=dict(color="#B0AAA0", width=1.2)))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), range=[-1, 1], domain=[0.12, 1]),
        title=dict(text="Commodity Correlation Monitor (Monthly)", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 CENTER: Supply Shock Monitor
# ---------------------------------------------------------------------------


def make_supply_shock():
    oil = load_silver("oil", "commodities")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=oil["Date"], y=oil["volatility_21d"],
        mode="lines", name="Oil Volatility",
        line=dict(color=THEME["amber"], width=1.2),
        fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)",
    ))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=0, b=15),
        showlegend=False,
        title=dict(text="Supply Shock Monitor", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), ticksuffix="%"),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 RIGHT: Inflation Hedge Performance
# ---------------------------------------------------------------------------


def make_inflation_hedge():
    """Compare Gold vs CPI indexed to base=100 using monthly data."""
    gold = load_silver("gold", "commodities")
    cpi = load_silver("cpi", "macro")

    # Resample gold to monthly end
    gold_monthly = gold.set_index("Date")["Close"].resample("ME").last()
    cpi_monthly = cpi.set_index("Date")["Close"]

    gold_idx = gold_monthly / gold_monthly.iloc[0] * 100
    cpi_idx = cpi_monthly / cpi_monthly.iloc[0] * 100

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=gold_idx.index, y=gold_idx, mode="lines", name="Gold",
                              line=dict(color=THEME["amber"], width=1.2)))
    fig.add_trace(go.Scatter(x=cpi_idx.index, y=cpi_idx, mode="lines+markers", name="CPI",
                              line=dict(color="#B0AAA0", width=1.2),
                              marker=dict(size=3, color="#B0AAA0")))

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"], font_size=11,
        margin=dict(l=30, r=10, t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=0.98, xanchor="right", x=1,
                    font=dict(size=9, color=THEME["text_secondary"]), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"])),
        yaxis=dict(gridcolor=THEME["gridcolor"], showgrid=True, tickfont=dict(size=12, color=THEME["text_secondary"]), title="Indexed (Base=100)"),
        title=dict(text="Inflation Hedge Performance (Monthly)", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM LEFT: Commodity Risk Matrix
# ---------------------------------------------------------------------------


def make_commodity_risk_matrix():
    """Correlation matrix using monthly returns for proper comparison."""
    oil_monthly = monthly_pct_change(load_silver("oil", "commodities").set_index("Date")["Close"].resample("ME").last())
    gold_monthly = monthly_pct_change(load_silver("gold", "commodities").set_index("Date")["Close"].resample("ME").last())
    cpi_monthly = monthly_pct_change(load_silver("cpi", "macro").set_index("Date")["Close"].resample("ME").last())
    dxy_monthly = monthly_pct_change(load_silver("dxy_fred", "macro").set_index("Date")["Close"].resample("ME").last())
    treasury_monthly = monthly_pct_change(load_silver("treasury_10y", "macro").set_index("Date")["Close"].resample("ME").last())

    series = {
        "Oil": oil_monthly,
        "Gold": gold_monthly,
        "Inflation": cpi_monthly,
        "DXY": dxy_monthly,
        "Treasury": treasury_monthly,
    }
    df = pd.DataFrame(series).dropna()
    corr = df.corr()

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
        title=dict(text="Commodity Risk Matrix (Monthly)", font=dict(size=20, color=THEME["font_color"]), x=0, xanchor="left", y=1, yanchor="top"),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM RIGHT: Geopolitical Stress Indicator
# ---------------------------------------------------------------------------


def make_geopolitical_stress():
    oil = load_silver("oil", "commodities")
    gas = load_silver("gas", "commodities")
    latest_oil = oil.iloc[-1]
    latest_gas = gas.iloc[-1]

    oil_vol = latest_oil["volatility_21d"]
    gas_vol = latest_gas["volatility_21d"]

    score = 0
    if oil_vol > 30: score += 1
    if gas_vol > 40: score += 1
    if latest_oil["simple_return"] < -0.05: score += 1

    if score >= 2:
        signal, color = "Commodity Shock", "#FF4444"
    elif score == 1:
        signal, color = "Geopolitical Stress", THEME["negative"]
    else:
        signal, color = "Stable", THEME["positive"]

    children = [
        html.Div("Geopolitical Stress Indicator", style={"fontSize": "12px", "fontWeight": "600", "color": THEME["font_color"], "marginBottom": "8px", "letterSpacing": "0.5px"}),
        html.Div(signal, style={
            "fontSize": "12px", "fontWeight": "700", "color": color,
            "fontFamily": "'IBM Plex Mono', monospace", "textAlign": "center",
            "padding": "10px", "backgroundColor": THEME["panel"],
            "border": f"1px solid {color}", "borderRadius": "2px", "marginBottom": "8px",
        }),
    ]

    inputs = [
        ("Oil Volatility", f"{oil_vol:.1f}%"),
        ("NatGas Spikes", f"{gas_vol:.1f}%"),
        ("Inflation Pressure", "Elevated" if oil_vol > 25 else "Stable"),
        ("Safe-Haven Demand", "Rising" if latest_gas["Close"] > gas["Close"].mean() else "Neutral"),
    ]
    for label, val in inputs:
        vcolor = THEME["negative"] if "Elevated" in val or "Rising" in val else THEME["positive"]
        children.append(html.Div(
            style={"display": "flex", "justifyContent": "space-between", "padding": "4px 0", "borderBottom": f"1px solid {THEME['border']}"},
            children=[
                html.Span(label, style={"fontSize": "14px", "color": THEME["text_secondary"]}),
                html.Span(val, style={"fontSize": "14px", "fontWeight": "600", "color": vcolor, "fontFamily": "'IBM Plex Mono', monospace"}),
            ],
        ))

    return html.Div(children, style={"padding": "0"})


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
                                    id="commodity-supercycle-chart",
                                    figure=make_supercycle_timeline(),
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
                                    figure=make_energy_structure(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_precious_metals(),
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
                                    figure=make_commodity_correlation(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_supply_shock(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_inflation_hedge(),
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
                                    figure=make_commodity_risk_matrix(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            children=[make_geopolitical_stress()],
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
    Output("commodity-supercycle-chart", "figure"),
    Input("commodity-timeframe-dropdown", "value"),
)
def update_supercycle(timeframe):
    return make_supercycle_timeline(timeframe)
