"""
pages/executive.py
Dashboard 01 — Executive Overview
Graphite Amber Bloomberg Edition
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html, callback, Input, Output

from pages._shared import (
    THEME, GOLD, SILVER, load_silver, load_kpis as _load_kpis, filter_by_timeframe,
    make_sparkline, make_kpi_card as _make_kpi_card,
)

EXECUTIVE_SIGNAL_COLORS = {
    "Positive": THEME["positive"], "Negative": THEME["negative"],
    "Hedge": THEME["amber"], "Risk": THEME["negative"],
    "Low": THEME["positive"], "Moderate": THEME["amber"],
    "High": THEME["negative"], "Extreme": "#FF4444",
}


def load_kpis():
    return _load_kpis("D01_Executive")


def make_kpi_card(row):
    return _make_kpi_card(row, signal_color_map=EXECUTIVE_SIGNAL_COLORS)


def _ytd_return(df: pd.DataFrame) -> float:
    """Return from first day of current year to latest."""
    if df.empty or "Date" not in df.columns:
        return np.nan
    latest_date = df["Date"].max()
    if pd.isna(latest_date):
        return np.nan
    ytd_start = df[df["Date"] >= pd.Timestamp(latest_date.year, 1, 1, tz="UTC")]
    if ytd_start.empty:
        return np.nan
    first = ytd_start["Close"].iloc[0]
    last = ytd_start["Close"].iloc[-1]
    return (last / first) - 1.0


# ---------------------------------------------------------------------------
# ROW 1: Global Market Composite Timeline (Full Width)
# ---------------------------------------------------------------------------


def make_timeline_chart(timeframe="1Y"):
    assets = {
        "S&P 500": ("sp500", "equities", THEME["amber"]),
        "Nasdaq": ("nasdaq", "equities", "#B0AAA0"),
        "Bitcoin": ("btc", "crypto", "#73C991"),
        "Gold": ("gold", "commodities", "#E06C75"),
    }

    fig = go.Figure()
    for label, (name, cat, color) in assets.items():
        df = filter_by_timeframe(load_silver(name, cat), timeframe)
        fig.add_trace(
            go.Scatter(
                x=df["Date"],
                y=df["cum_return"] * 100,
                mode="lines",
                name=label,
                line=dict(color=color, width=1.2),
            )
        )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"],
        plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"],
        font_size=11,
        font_family="'IBM Plex Sans', sans-serif",
        margin=dict(l=35, r=15, t=0, b=25),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=0.98,
            xanchor="right",
            x=1,
            font=dict(size=10, color=THEME["text_secondary"]),
            bgcolor="rgba(0,0,0,0)",
        ),
        xaxis=dict(
            gridcolor=THEME["gridcolor"],
            linecolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
        ),
        yaxis=dict(
            gridcolor=THEME["gridcolor"],
            linecolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
            ticksuffix="%",
            title=dict(
                text="Normalized Performance",
                font=dict(size=10, color=THEME["text_secondary"]),
            ),
        ),
        title=dict(
            text="Global Market Composite Timeline",
            font=dict(
                size=13, color=THEME["font_color"], family="'IBM Plex Sans', sans-serif"
            ),
            x=0,
            xanchor="left",
            y=0.98,
            yanchor="top",
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 LEFT: Asset Class Performance (Real Data)
# ---------------------------------------------------------------------------


def make_allocation_donut():
    """Show YTD performance by asset class using real data from Silver layer.

    Uses a horizontal bar chart instead of a donut to properly display
    negative and positive returns without visual distortion.
    """
    asset_classes = {
        "Equities (SPY)": ("sp500", "equities"),
        "Bitcoin": ("btc", "crypto"),
        "Gold": ("gold", "commodities"),
        "Oil": ("oil", "commodities"),
    }

    labels = []
    values = []
    colors = []

    for label, (name, cat) in asset_classes.items():
        try:
            df = load_silver(name, cat)
            ytd = _ytd_return(df) * 100 if not df.empty else 0
            labels.append(label)
            values.append(ytd if not np.isnan(ytd) else 0)
            colors.append(THEME["amber"] if ytd >= 0 else THEME["negative"])
        except (FileNotFoundError, Exception):
            continue

    if not labels:
        labels = ["Equities"]
        values = [0]
        colors = [THEME["amber"]]

    fig = go.Figure(
        data=[
            go.Bar(
                x=values,
                y=labels,
                orientation="h",
                marker=dict(color=colors, line=dict(color=THEME["border"], width=0.5)),
                text=[f"{v:+.1f}%" for v in values],
                textposition="outside",
                textfont=dict(size=10, color=THEME["font_color"], family="'IBM Plex Mono', monospace"),
                hovertemplate="%{y}: %{x:+.1f}% YTD<extra></extra>",
            )
        ]
    )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"],
        plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"],
        font_size=11,
        margin=dict(l=10, r=10, t=20, b=10),
        showlegend=False,
        xaxis=dict(
            gridcolor=THEME["gridcolor"],
            linecolor=THEME["gridcolor"],
            tickfont=dict(size=10, color=THEME["text_secondary"], family="'IBM Plex Mono', monospace"),
            ticksuffix="%",
        ),
        yaxis=dict(
            gridcolor="rgba(0,0,0,0)",
            linecolor=THEME["gridcolor"],
            tickfont=dict(size=10, color=THEME["font_color"]),
            autorange="reversed",
        ),
        title=dict(
            text="Asset Class YTD Performance",
            font=dict(size=14, color=THEME["font_color"]),
            x=0,
            xanchor="left",
            y=0.98,
            yanchor="top",
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 2 RIGHT: Top Movers Panel (Table)
# ---------------------------------------------------------------------------


def make_top_movers_table():
    assets = [
        ("S&P 500", "sp500", "equities"),
        ("Nasdaq", "nasdaq", "equities"),
        ("AAPL", "aapl", "equities"),
        ("NVDA", "nvda", "equities"),
        ("BTC", "btc", "crypto"),
        ("ETH", "eth", "crypto"),
        ("Gold", "gold", "commodities"),
        ("Oil", "oil", "commodities"),
    ]

    rows = []
    for label, name, cat in assets:
        df = load_silver(name, cat)
        last = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else last
        price = last["Close"]
        change = ((price / prev["Close"]) - 1) * 100 if prev["Close"] != 0 else 0
        vol = last.get("Volume", np.nan)
        vol_str = f"{vol / 1e6:.2f}M" if pd.notna(vol) else "—"
        rows.append(
            {
                "Asset": label,
                "Price": f"{price:,.2f}",
                "Daily %": change,
                "Volume": vol_str,
            }
        )

    df_table = pd.DataFrame(rows).sort_values("Daily %", ascending=False)

    header = html.Thead(
        html.Tr(
            [
                html.Th(
                    c,
                    style={
                        "padding": "6px 8px",
                        "fontSize": "12px",
                        "textTransform": "uppercase",
                        "letterSpacing": "0.5px",
                        "color": THEME["text_secondary"],
                        "borderBottom": f"1px solid {THEME['border']}",
                        "fontWeight": "600",
                    },
                )
                for c in df_table.columns
            ]
        )
    )

    body_rows = []
    for _, r in df_table.iterrows():
        color = THEME["positive"] if r["Daily %"] >= 0 else THEME["negative"]
        body_rows.append(
            html.Tr(
                [
                    html.Td(
                        r["Asset"],
                        style={
                            "padding": "5px 8px",
                            "fontSize": "12px",
                            "color": THEME["font_color"],
                            "fontFamily": "'IBM Plex Sans', sans-serif",
                            "borderBottom": f"1px solid {THEME['border']}",
                        },
                    ),
                    html.Td(
                        r["Price"],
                        style={
                            "padding": "5px 8px",
                            "fontSize": "12px",
                            "color": THEME["font_color"],
                            "fontFamily": "'Inter', sans-serif",
                            "borderBottom": f"1px solid {THEME['border']}",
                        },
                    ),
                    html.Td(
                        f"{r['Daily %']:+.2f}%",
                        style={
                            "padding": "5px 8px",
                            "fontSize": "12px",
                            "color": color,
                            "fontFamily": "'Inter', sans-serif",
                            "fontWeight": "600",
                            "borderBottom": f"1px solid {THEME['border']}",
                        },
                    ),
                    html.Td(
                        r["Volume"],
                        style={
                            "padding": "5px 8px",
                            "fontSize": "12px",
                            "color": THEME["text_secondary"],
                            "fontFamily": "'Inter', sans-serif",
                            "borderBottom": f"1px solid {THEME['border']}",
                        },
                    ),
                ]
            )
        )

    body = html.Tbody(body_rows)

    return html.Div(
        style={"display": "flex", "flexDirection": "column", "height": "100%"},
        children=[
            html.Div(
                "Top Movers Panel",
                style={
                    "fontSize": "14px",
                    "fontWeight": "600",
                    "color": THEME["font_color"],
                    "marginBottom": "6px",
                    "letterSpacing": "0.5px",
                    "flex": "0 0 auto",
                },
            ),
            html.Div(
                style={"flex": "1", "overflowY": "auto", "minHeight": "0"},
                children=[
                    html.Table(
                        [header, body],
                        style={
                            "width": "100%",
                            "borderCollapse": "collapse",
                            "fontSize": "12px",
                        },
                    )
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------
# ROW 3 LEFT: Market Breadth Indicator (Area Chart)
# ---------------------------------------------------------------------------


def make_breadth_chart():
    sp500 = load_silver("sp500", "equities")
    sp500["positive"] = (sp500["simple_return"] > 0).astype(int)
    sp500["breadth"] = sp500["positive"].rolling(20, min_periods=10).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=sp500["Date"],
            y=sp500["breadth"] * 100,
            mode="lines",
            name="Advancing Ratio",
            line=dict(color=THEME["amber"], width=1.2),
            fill="tozeroy",
            fillcolor="rgba(242, 184, 75, 0.1)",
        )
    )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"],
        plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"],
        font_size=11,
        margin=dict(l=25, r=10, t=20, b=15),
        showlegend=False,
        title=dict(
            text="Market Breadth Indicator",
            font=dict(size=20, color=THEME["font_color"]),
            x=0,
            xanchor="left",
            y=0.98,
            yanchor="top",
        ),
        xaxis=dict(
            gridcolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
        ),
        yaxis=dict(
            gridcolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
            ticksuffix="%",
            range=[0, 100],
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 CENTER: Sector Rotation Monitor (Real ETF Momentum)
# ---------------------------------------------------------------------------


def make_sector_rotation():
    """Compute sector momentum from real sector ETF data in Silver layer."""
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
            # 63-day momentum (3 months)
            mom = ((df["Close"].iloc[-1] / df["Close"].iloc[-63]) - 1) * 100
            sectors.append(label)
            momentum.append(round(mom, 1))
            colors.append(THEME["amber"] if mom > 5 else THEME["positive"] if mom > 0 else THEME["negative"])
        except (FileNotFoundError, IndexError):
            continue

    if not sectors:
        # Fallback if sector ETFs not yet ingested
        sectors = ["Technology", "Energy", "Financials"]
        momentum = [0, 0, 0]
        colors = [THEME["text_secondary"]] * 3

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=momentum,
            y=sectors,
            orientation="h",
            marker=dict(color=colors, line=dict(color=THEME["border"], width=1)),
            text=[f"{m:+.1f}%" for m in momentum],
            textposition="outside",
            textfont=dict(size=10, color=THEME["font_color"]),
            hovertemplate="%{y}: %{x:+.1f}%<extra></extra>",
        )
    )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"],
        plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"],
        font_size=11,
        margin=dict(l=80, r=30, t=20, b=15),
        showlegend=False,
        title=dict(
            text="Sector Rotation (3M Momentum)",
            font=dict(size=14, color=THEME["font_color"]),
            x=0,
            xanchor="left",
            y=1,
            yanchor="top",
        ),
        xaxis=dict(
            gridcolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
            title="Return %",
        ),
        yaxis=dict(
            gridcolor=THEME["gridcolor"],
            showgrid=False,
            tickfont=dict(size=12, color=THEME["font_color"]),
            domain=[0, 0.95],
        ),
        bargap=0.4,
    )
    return fig


# ---------------------------------------------------------------------------
# ROW 3 RIGHT: Intraday Volatility Monitor (Line Chart)
# ---------------------------------------------------------------------------


def make_intraday_vol():
    sp500 = load_silver("sp500", "equities")
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=sp500["Date"],
            y=sp500["volatility_21d"],
            mode="lines",
            name="Volatility",
            line=dict(color=THEME["amber"], width=1.2),
        )
    )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"],
        plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"],
        font_size=11,
        margin=dict(l=25, r=10, t=0, b=15),
        showlegend=False,
        title=dict(
            text="Intraday Volatility Monitor",
            font=dict(size=14, color=THEME["font_color"]),
            x=0,
            xanchor="left",
            y=0.98,
            yanchor="top",
        ),
        xaxis=dict(
            gridcolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
        ),
        yaxis=dict(
            gridcolor=THEME["gridcolor"],
            showgrid=True,
            tickfont=dict(size=12, color=THEME["text_secondary"]),
            ticksuffix="%",
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM: Cross-Asset Correlation Matrix
# ---------------------------------------------------------------------------


def make_correlation_heatmap():
    try:
        df = pd.read_parquet(GOLD / "cross_asset_correlation.parquet")
        latest = (
            df[df["window"] == "90d"]
            .sort_values("date")
            .groupby(["asset_a", "asset_b"])
            .tail(1)
        )
        pivot = latest.pivot(index="asset_a", columns="asset_b", values="correlation")
        all_assets = ["SP500", "Nasdaq", "BTC", "Gold", "Oil", "DXY"]
        pivot = pivot.reindex(index=all_assets, columns=all_assets)

        if pivot.isnull().all().all():
            # Fallback: calculate from silver data if gold parquet is empty
            assets = {
                "SP500": ("sp500", "equities"),
                "Nasdaq": ("nasdaq", "equities"),
                "BTC": ("btc", "crypto"),
                "Gold": ("gold", "commodities"),
                "Oil": ("oil", "commodities"),
                "DXY": ("dxy_fred", "macro"),
            }
            returns = {}
            for name, (file, cat) in assets.items():
                d = load_silver(file, cat).set_index("Date")["Close"].pct_change()
                returns[name] = d
            df_ret = pd.DataFrame(returns).dropna()
            pivot = df_ret.corr()
            pivot = pivot.reindex(index=all_assets, columns=all_assets)

        z_text = [[f"{v:.2f}" if pd.notna(v) else "—" for v in row] for row in pivot.values]
    except Exception as e:
        print(f"Error in make_correlation_heatmap: {e}")
        fig = go.Figure()
        fig.add_annotation(text=f"Data Error: {e}", showarrow=False, font=dict(size=14, color="red"))
        fig.update_layout(paper_bgcolor=THEME["paper_bgcolor"], plot_bgcolor=THEME["plot_bgcolor"])
        return fig

    fig = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale=[
                [0, "#E06C75"],
                [0.25, "#2A2A2F"],
                [0.5, "#2A2A2F"],
                [0.75, "#2A2A2F"],
                [1, "#F2B84B"],
            ],
            zmid=0,
            zmin=-1,
            zmax=1,
            text=z_text,
            texttemplate="%{text}",
            textfont=dict(size=10, color="#F5F2EA"),
            hovertemplate="%{x} vs %{y}<br>Correlation: %{z:.3f}<extra></extra>",
        )
    )

    fig.update_layout(
        paper_bgcolor=THEME["paper_bgcolor"],
        plot_bgcolor=THEME["plot_bgcolor"],
        font_color=THEME["font_color"],
        font_size=11,
        margin=dict(l=45, r=15, t=20, b=35),
        xaxis=dict(side="bottom", tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        yaxis=dict(tickfont=dict(size=12, color=THEME["font_color"]), domain=[0, 1]),
        title=dict(
            text="Cross-Asset Correlation Matrix (90d)",
            font=dict(size=20, color=THEME["font_color"]),
            x=0,
            xanchor="left",
            y=1,
            yanchor="top",
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# BOTTOM RIGHT: Market Regime Indicator
# ---------------------------------------------------------------------------


def make_regime_indicator():
    regime = pd.read_parquet(GOLD / "macro_regime.parquet")
    latest = regime.iloc[-1]

    # Use computed regime data from Gold layer
    inputs = [
        ("Macro Regime", latest.get("regime", "Unknown")),
        ("Inflation", latest.get("inflation_regime", "Unknown")),
        ("Liquidity", latest.get("liquidity_regime", "Unknown")),
        ("Risk Sentiment", latest.get("risk_regime", "Unknown")),
    ]

    regime_colors = {
        "Risk-On": THEME["positive"],
        "Risk-Off": THEME["negative"],
        "Neutral": THEME["amber"],
        "Transitional": THEME["text_secondary"],
        "Expansion": THEME["positive"],
        "Slowdown": THEME["amber"],
        "Stagflation": "#FF4444",
        "Recession": THEME["negative"],
        "Recovery": THEME["positive"],
        "Low": THEME["positive"],
        "Moderate": THEME["amber"],
        "High": THEME["negative"],
        "Extreme": "#FF4444",
        "Loose": THEME["positive"],
        "Tight": THEME["negative"],
        "Unknown": "#555555",
    }

    title = html.Div(
        "Market Regime",
        style={
            "fontSize": "14px",
            "fontWeight": "600",
            "color": THEME["font_color"],
            "marginBottom": "8px",
            "letterSpacing": "0.5px",
            "flex": "0 0 auto",
        },
    )
    items = []
    for label, val in inputs:
        color = regime_colors.get(val, THEME["text_secondary"])
        items.append(
            html.Div(
                style={
                    "display": "flex",
                    "justifyContent": "space-between",
                    "alignItems": "center",
                    "padding": "5px 0",
                    "borderBottom": f"1px solid {THEME['border']}",
                },
                children=[
                    html.Span(
                        label, style={"fontSize": "12px", "color": THEME["text_secondary"]}
                    ),
                    html.Span(
                        val,
                        style={
                            "fontSize": "12px",
                            "fontWeight": "600",
                            "color": color,
                            "fontFamily": "'Inter', sans-serif",
                        },
                    ),
                ],
            )
        )

    return html.Div(
        style={"display": "flex", "flexDirection": "column", "height": "100%", "padding": "0"},
        children=[
            title,
            html.Div(
                style={"flex": "1", "overflowY": "auto", "minHeight": "0"}, children=items
            ),
        ],
    )


# ---------------------------------------------------------------------------
# LAYOUT
# ---------------------------------------------------------------------------
kpi_df = load_kpis()

layout = html.Div(
    className="viewport-dashboard",
    children=[
        # KPI Strip (6 cards)
        html.Div(
            className="kpi-strip",
            children=[make_kpi_card(row) for _, row in kpi_df.iterrows()],
        ),
        # Dashboard Grid
        html.Div(
            className="dashboard-grid",
            children=[
                # ROW 1: Global Market Composite Timeline (Full Width)
                html.Div(
                    className="grid-row",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    id="exec-timeline-chart",
                                    figure=make_timeline_chart(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                    ],
                ),
                # ROW 2: Allocation + Top Movers
                html.Div(
                    className="grid-row cols-2-60-40",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_allocation_donut(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="panel-wrapper",
                            children=[make_top_movers_table()],
                        ),
                    ],
                ),
                # ROW 3: Three Equal Columns
                html.Div(
                    className="grid-row cols-3",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_breadth_chart(),
                                    config={"displayModeBar": False, "responsive": True},
                                    className="chart-fill",
                                )
                            ],
                        ),
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_sector_rotation(),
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
                # BOTTOM: Correlation Matrix + Regime Indicator
                html.Div(
                    className="grid-row cols-2-67-33",
                    children=[
                        html.Div(
                            className="chart-wrapper",
                            children=[
                                dcc.Graph(
                                    figure=make_correlation_heatmap(),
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
    Output("exec-timeline-chart", "figure"),
    Input("exec-timeframe-dropdown", "value"),
)
def update_timeline(timeframe):
    return make_timeline_chart(timeframe)
