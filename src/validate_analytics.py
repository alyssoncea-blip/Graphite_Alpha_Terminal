"""
Graphite Alpha Terminal — Deep Financial Analytics Validation
"""
import pandas as pd
import numpy as np

print("=== TREASURY SPREAD (10Y - 2Y) ===")
t10 = pd.read_parquet("silver/macro/treasury_10y.parquet")
t2 = pd.read_parquet("silver/macro/treasury_2y.parquet")
merged = pd.merge(t10[["Date", "Close"]], t2[["Date", "Close"]], on="Date", suffixes=("_10y", "_2y"))
merged["spread"] = merged["Close_10y"] - merged["Close_2y"]
print(f"Spread range: {merged['spread'].min():.2f}% to {merged['spread'].max():.2f}%")
print(f"Current spread: {merged['spread'].iloc[-1]:.2f}%")
print(f"Inversions (spread < 0): {(merged['spread'] < 0).sum()} days")
print()

print("=== BTC DOMINANCE VALIDATION ===")
btc = pd.read_parquet("silver/crypto/btc.parquet")
eth = pd.read_parquet("silver/crypto/eth.parquet")
merged_crypto = pd.merge(btc[["Date", "Close"]], eth[["Date", "Close"]], on="Date", suffixes=("_btc", "_eth"))
merged_crypto["dominance"] = merged_crypto["Close_btc"] / (merged_crypto["Close_btc"] + merged_crypto["Close_eth"]) * 100
print(f"BTC Dominance range: {merged_crypto['dominance'].min():.1f}% to {merged_crypto['dominance'].max():.1f}%")
print(f"Current dominance: {merged_crypto['dominance'].iloc[-1]:.1f}%")
print()

print("=== INFLATION CALCULATION (CPI YoY) ===")
cpi = pd.read_parquet("silver/macro/cpi.parquet")
cpi_yoy = cpi["Close"].pct_change(periods=12) * 100
print(f"Current CPI YoY: {cpi_yoy.iloc[-1]:.2f}%")
print(f"CPI YoY range: {cpi_yoy.min():.2f}% to {cpi_yoy.max():.2f}%")
print()

print("=== RISK-ON/RISK-OFF CLASSIFICATION ===")
vix = pd.read_parquet("silver/risk/vix.parquet")
latest_vix = vix["Close"].iloc[-1]
print(f"Current VIX: {latest_vix:.2f}")
if latest_vix < 20:
    print("Classification: Risk-On (VIX < 20)")
elif latest_vix > 30:
    print("Classification: Risk-Off (VIX > 30)")
else:
    print("Classification: Transitional (VIX 20-30)")

print()
print("=== CORRELATION MATRIX SUMMARY ===")
corr = pd.read_parquet("gold/cross_asset_correlation.parquet")
print(f"Total records: {len(corr):,}")
print(f"Windows: {corr['window'].value_counts().to_dict()}")
print(f"Assets: {corr['asset_a'].nunique()} unique")
print(f"Date range: {corr['date'].min()} to {corr['date'].max()}")
print(f"NaN correlations: {corr['correlation'].isna().sum()}")
print(f"Correlations outside [-1,1]: {((corr['correlation'] < -1.01) | (corr['correlation'] > 1.01)).sum()}")

print()
print("=== REGIME DISTRIBUTION ===")
regime = pd.read_parquet("gold/macro_regime.parquet")
print(f"Records: {len(regime):,}")
print(f"Regime distribution: {regime['regime'].value_counts().to_dict()}")
print(f"Date range: {regime['Date'].min()} to {regime['Date'].max()}")
