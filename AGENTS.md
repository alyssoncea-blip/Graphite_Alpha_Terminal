# AGENTS.md

## Repository type
Static design-spec and asset archive. **No code, build system, tests, or dependencies.**

## What lives here
- `financial_dashboards_kpis.txt` — Master specification document (~2,500 lines) defining 5 institutional financial dashboards:
  1. Executive Executive
  2. Equities Intelligence
  3. Macroeconomic Intelligence
  4. Commodities Intelligence
  5. Crypto & Risk Intelligence
- `dashboard_kpis_financial_intelligence.xlsx` — Structured KPI data / lookup tables.
- `📈_DASHBOARD_*.jpeg` — Visual reference renders of the dashboards.

## Design system constraints (from spec)
- **Theme:** "Graphite Amber Bloomberg"
- **Palette:** Background `#0B0B0C`, Panels `#121214`, Cards `#18181B`, Borders `#2A2A2F`, Primary Text `#F5F2EA`, Amber Highlight `#F2B84B`, Positive `#73C991`, Negative `#E06C75`.
- **Typography:** IBM Plex Sans, Inter.
- **Charts:** Plotly with `paper_bgcolor='#0B0B0C'` and `plot_bgcolor='#0B0B0C'`, thin amber lines, muted grids, transparent backgrounds.
- **Aesthetic:** Institutional / Bloomberg Terminal style. Avoid retail/gaming/neon visuals, rounded cards, or excessive animations.

## Agent workflow notes
- Do **not** run `npm install`, `pip install`, `pytest`, `build`, `lint`, etc. Nothing will resolve.
- Treat `financial_dashboards_kpis.txt` as the single source of truth for dashboard layout, KPI definitions, formulas, cross-analysis, and UX intent.
- Preserve existing filename conventions when adding new assets (e.g., `📈_DASHBOARD_XX_—_Name_YYYYMMDD.jpeg`).
- If generating code from this spec, default to Python + Plotly/Dash or Streamlit to match the prescribed chart style and theme.
