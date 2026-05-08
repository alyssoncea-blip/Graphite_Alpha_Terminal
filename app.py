"""
app.py
Graphite Alpha Terminal — Institutional Financial Dashboards
Plotly Dash application with Graphite Amber Bloomberg theme.
"""
from datetime import datetime, timezone

import dash
from dash import callback, dcc, html
from dash.dependencies import Input, Output

# Initialize Dash app with multi-page support
app = dash.Dash(
    __name__,
    suppress_callback_exceptions=True,
    external_stylesheets=[
        "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600;700&family=Inter:wght@300;400;500;600;700&display=swap",
    ],
)
app.title = "Graphite Alpha Terminal"
server = app.server

# ---------------------------------------------------------------------------
# THEME CONSTANTS
# ---------------------------------------------------------------------------
COLORS = {
    "bg": "#0B0B0C",
    "panel": "#121214",
    "card": "#18181B",
    "border": "#2A2A2F",
    "text": "#2C2B28",
    "text_secondary": "#B0AAA0",
    "amber": "#F2B84B",
    "positive": "#73C991",
    "negative": "#E06C75",
}

# ---------------------------------------------------------------------------
# NAVIGATION BAR
# ---------------------------------------------------------------------------
nav_bar = html.Div(
    className="nav-bar",
    children=[
        html.Div(
            className="nav-brand",
            children=[
                html.Span("GRAPHITE", className="brand-graphite"),
                html.Span(" ALPHA", className="brand-alpha"),
            ],
        ),
        html.Div(
            className="nav-tabs",
            children=[
                dcc.Link("Executive", href="/executive", className="nav-tab", id="tab-executive"),
                dcc.Link("Equities", href="/equities", className="nav-tab", id="tab-equities"),
                dcc.Link("Macro", href="/macro", className="nav-tab", id="tab-macro"),
                dcc.Link("Commodities", href="/commodities", className="nav-tab", id="tab-commodities"),
                dcc.Link("Crypto", href="/crypto", className="nav-tab", id="tab-crypto"),
            ],
        ),
        html.Div(
            className="nav-meta",
            children=[
                html.Div(id="nav-filter-slot", className="nav-filter-slot"),
                html.Span("UTC ", className="meta-label"),
                html.Span(id="utc-clock", className="meta-value"),
                html.Span(" | ", className="meta-separator"),
                html.Span(id="market-status", className="meta-value"),
            ],
        ),
    ],
)

# ---------------------------------------------------------------------------
# LAYOUT
# ---------------------------------------------------------------------------
app.layout = html.Div(
    className="terminal-root",
    children=[
        dcc.Location(id="url", refresh=False),
        dcc.Interval(id="interval-clock", interval=1000),  # 1s for clock
        nav_bar,
        html.Div(id="page-content", className="page-content"),
    ],
)

# ---------------------------------------------------------------------------
# ROUTING
# ---------------------------------------------------------------------------

from pages.executive import layout as executive_layout
from pages.equities import layout as equities_layout
from pages.macro import layout as macro_layout
from pages.commodities import layout as commodities_layout
from pages.crypto import layout as crypto_layout


@callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    if pathname in ("/", "/executive", None, ""):
        return executive_layout
    if pathname == "/equities":
        return equities_layout
    if pathname == "/macro":
        return macro_layout
    if pathname == "/commodities":
        return commodities_layout
    if pathname == "/crypto":
        return crypto_layout
    return html.Div([
        html.Div("404", style={"fontSize": "72px", "fontWeight": "700", "color": COLORS["amber"], "fontFamily": "'IBM Plex Mono', monospace"}),
        html.Div("Page not found", style={"fontSize": "14px", "color": COLORS["text_secondary"], "marginTop": "-8px"}),
        dcc.Link("Return to Executive", href="/executive", style={"fontSize": "12px", "color": COLORS["amber"], "textDecoration": "none", "borderBottom": f"1px solid {COLORS['amber']}"}),
    ], style={"display": "flex", "flexDirection": "column", "alignItems": "center", "justifyContent": "center", "height": "60vh"})


@app.callback(
    Output("nav-filter-slot", "children"),
    Input("url", "pathname"),
)
def update_nav_filters(pathname):
    base_style = {
        "backgroundColor": COLORS["panel"],
        "border": f"1px solid {COLORS['border']}",
        "color": COLORS["text"],
        "fontSize": "11px",
        "fontFamily": "'IBM Plex Sans', sans-serif",
        "width": "120px",
    }
    if pathname in ("/", "/executive", None, ""):
        return dcc.Dropdown(
            id="exec-timeframe-dropdown",
            options=[{"label": t, "value": t} for t in ["1M", "3M", "6M", "1Y", "5Y"]],
            value="1Y",
            clearable=False,
            style=base_style,
        )
    if pathname == "/equities":
        return dcc.Dropdown(
            id="equities-timeframe-dropdown",
            options=[{"label": t, "value": t} for t in ["1D", "5D", "1M", "3M", "6M", "YTD", "1Y", "5Y"]],
            value="1Y",
            clearable=False,
            style=base_style,
        )
    if pathname == "/macro":
        return dcc.Dropdown(
            id="macro-timeframe-dropdown",
            options=[{"label": t, "value": t} for t in ["1M", "3M", "6M", "1Y", "5Y"]],
            value="1Y",
            clearable=False,
            style=base_style,
        )
    if pathname == "/commodities":
        return dcc.Dropdown(
            id="commodity-timeframe-dropdown",
            options=[{"label": t, "value": t} for t in ["1M", "3M", "6M", "1Y", "5Y"]],
            value="1Y",
            clearable=False,
            style=base_style,
        )
    if pathname == "/crypto":
        return dcc.Dropdown(
            id="crypto-timeframe-dropdown",
            options=[{"label": t, "value": t} for t in ["1M", "3M", "6M", "1Y", "5Y"]],
            value="1Y",
            clearable=False,
            style=base_style,
        )
    return None


@app.callback(
    Output("utc-clock", "children"),
    Input("interval-clock", "n_intervals"),
)
def update_clock(_):
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


@app.callback(
    Output("market-status", "children"),
    Input("interval-clock", "n_intervals"),
)
def update_market_status(_):
    now = datetime.now(timezone.utc)
    hour = now.hour
    weekday = now.weekday()
    if weekday >= 5:
        return html.Span("CLOSED", className="status-closed")
    if 13 <= hour < 20:
        return html.Span("OPEN", className="status-open")
    return html.Span("PRE-MKT", className="status-premkt")


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8050)
