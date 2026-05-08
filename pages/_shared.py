"""
pages/_shared.py
Shared components for all dashboard pages.
Graphite Amber Bloomberg Edition
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

GOLD = Path("gold")
SILVER = Path("silver")

THEME = {
    "paper_bgcolor": "#0B0B0C",
    "plot_bgcolor": "#0B0B0C",
    "font_color": "#F5F2EA",
    "gridcolor": "#2A2A2F",
    "bg": "#0B0B0C",
    "panel": "#121214",
    "card": "#18181B",
    "border": "#2A2A2F",
    "amber": "#F2B84B",
    "positive": "#73C991",
    "negative": "#E06C75",
    "text_secondary": "#B0AAA0",
}

DEFAULT_TIMEFRAME_MAP = {
    "1M": pd.DateOffset(months=1),
    "3M": pd.DateOffset(months=3),
    "6M": pd.DateOffset(months=6),
    "1Y": pd.DateOffset(years=1),
    "5Y": pd.DateOffset(years=5),
}

EQUITIES_TIMEFRAME_MAP = {
    "1D": pd.DateOffset(days=1),
    "5D": pd.DateOffset(days=5),
    "1M": pd.DateOffset(months=1),
    "3M": pd.DateOffset(months=3),
    "6M": pd.DateOffset(months=6),
    "YTD": pd.DateOffset(months=12),
    "1Y": pd.DateOffset(years=1),
    "5Y": pd.DateOffset(years=5),
}


def load_silver(name, category):
    """Load a silver parquet file and return sorted DataFrame."""
    df = pd.read_parquet(SILVER / category / f"{name}.parquet")
    df["Date"] = pd.to_datetime(df["Date"], utc=True)
    return df.sort_values("Date").reset_index(drop=True)


def load_kpis(dashboard_id):
    """Load KPI metrics filtered by dashboard ID, returning only the latest snapshot."""
    df = pd.read_parquet(GOLD / "kpi_metrics.parquet")
    df = df[df["dashboard"] == dashboard_id]
    if "date" in df.columns:
        latest_date = df["date"].max()
        df = df[df["date"] == latest_date]
    return df.reset_index(drop=True)


def filter_by_timeframe(df, timeframe, mapping=None):
    """Filter DataFrame by relative timeframe."""
    if df.empty or "Date" not in df.columns:
        return df
    if mapping is None:
        mapping = DEFAULT_TIMEFRAME_MAP
    end = df["Date"].max()
    if timeframe == "YTD":
        start = pd.Timestamp(end.year, 1, 1, tz="UTC")
    else:
        start = end - mapping.get(timeframe, pd.DateOffset(years=10))
    return df[df["Date"] >= start].copy()


def make_sparkline(data, color=THEME["amber"], fill=True, height=24):
    """Create a minimal sparkline chart."""
    fig = go.Figure()
    if fill:
        fig.add_trace(go.Scatter(
            y=data, mode="lines", line=dict(color=color, width=1.5),
            fill="tozeroy", fillcolor="rgba(242, 184, 75, 0.08)", hoverinfo="skip",
        ))
    else:
        fig.add_trace(go.Scatter(
            y=data, mode="lines", line=dict(color=color, width=1.5), hoverinfo="skip",
        ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        height=height, showlegend=False,
    )
    return fig


def make_kpi_card(row, signal_color_map=None):
    """Create a standardized KPI card component.

    Args:
        row: DataFrame row with kpi_name, value_formatted, signal, change_1d, sparkline_data
        signal_color_map: Dict mapping signal strings to colors. Defaults to generic mapping.
    """
    if signal_color_map is None:
        signal_color_map = {
            "Positive": THEME["positive"], "Negative": THEME["negative"],
            "Neutral": THEME["amber"], "Hedge": THEME["amber"],
            "Risk": THEME["negative"], "Low": THEME["positive"],
            "Moderate": THEME["amber"], "High": THEME["negative"],
            "Extreme": "#FF4444", "Stable": THEME["positive"],
        }

    signal = row.get("signal", "Neutral")
    signal_color = signal_color_map.get(signal, THEME["text_secondary"])
    change_color = THEME["positive"] if row.get("change_1d", 0) >= 0 else THEME["negative"]

    sparkline = []
    try:
        sparkline = json.loads(row["sparkline_data"])
    except Exception:
        pass

    return html.Div(
        className="kpi-card",
        style={
            "backgroundColor": THEME["card"],
            "border": f"1px solid {THEME['border']}",
            "borderRadius": "2px",
            "padding": "6px 8px",
            "display": "flex",
            "flexDirection": "column",
            "gap": "2px",
            "justifyContent": "space-between",
        },
        children=[
            html.Div([
                html.Div(row["kpi_name"], className="kpi-title", style={
                    "fontSize": "11px", "fontWeight": "600", "color": THEME["text_secondary"],
                    "textTransform": "uppercase", "letterSpacing": "0.5px",
                }),
                html.Div(signal, className="kpi-signal", style={
                    "fontSize": "7px", "fontWeight": "700", "color": signal_color,
                    "textTransform": "uppercase", "letterSpacing": "0.3px",
                    "border": f"1px solid {signal_color}", "padding": "1px 4px",
                    "borderRadius": "2px", "display": "inline-block", "marginTop": "2px",
                }) if signal else None,
            ], style={
                "margin": "-6px -8px 0 -8px",
                "padding": "4px 8px 3px 8px",
                "borderBottom": f"1px solid {THEME['border']}",
                "backgroundColor": "rgba(18, 18, 20, 0.5)",
            }),
            html.Div(row["value_formatted"], className="kpi-value", style={
                "fontSize": "24px", "fontWeight": "700", "color": THEME["font_color"],
                "fontFamily": "'IBM Plex Mono', monospace", "lineHeight": "1.1",
            }),
            html.Div(
                f"{'+' if row.get('change_1d', 0) >= 0 else ''}{row.get('change_1d', 0):.2f}% 1d",
                className="kpi-change",
                style={"fontSize": "10px", "fontWeight": "600", "color": change_color, "fontFamily": "'IBM Plex Mono', monospace"},
            ),
            dcc.Graph(
                figure=make_sparkline(sparkline, color=change_color, height=20),
                config={"displayModeBar": False}, style={"height": "20px"},
            ) if sparkline else html.Div(style={"height": "20px"}),
        ],
    )


def monthly_pct_change(series):
    """Calculate month-over-month percentage change without pandas deprecation warnings."""
    return (series / series.shift(1)) - 1
