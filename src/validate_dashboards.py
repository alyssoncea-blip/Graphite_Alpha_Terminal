"""
Graphite Alpha Terminal — Dashboard Performance & Endpoint Validation
"""
import json
import sys
import time
from pathlib import Path

import requests

BASE_URL = "http://localhost:8050"
ENDPOINTS = {
    "/": "Executive",
    "/equities": "Equities Intelligence",
    "/macro": "Macroeconomic Intelligence",
    "/commodities": "Commodities Intelligence",
    "/crypto": "Crypto & Risk Intelligence",
}

REQUIRED_SNIPPETS = {
    "/": ["Global Market Composite Timeline", "exec-timeline-chart", "Cross-Asset Correlation Matrix"],
    "/equities": ["eq-ticker-dropdown", "eq-timeframe-dropdown", "eq-candlestick-chart", "eq-performance-chart"],
    "/macro": ["macro-policy-chart", "Yield Curve Structure", "Economic Regime"],
    "/commodities": ["commodity-supercycle-chart", "Commodity Supercycle", "Geopolitical Stress"],
    "/crypto": ["crypto-timeline-chart", "BTC Dominance", "Risk-On"],
}

results = {
    "endpoints": {},
    "performance": {},
    "errors": [],
    "warnings": [],
}

print("="*70)
print("DASHBOARD PERFORMANCE & ENDPOINT VALIDATION")
print("="*70)

for path, name in ENDPOINTS.items():
    url = f"{BASE_URL}{path}"
    try:
        start = time.time()
        resp = requests.get(url, timeout=30)
        elapsed = time.time() - start
        
        status = resp.status_code
        size_kb = len(resp.content) / 1024
        
        results["endpoints"][path] = {
            "name": name,
            "status": status,
            "load_time_ms": round(elapsed * 1000, 1),
            "size_kb": round(size_kb, 1),
        }
        
        if status != 200:
            results["errors"].append(f"{name} ({path}): HTTP {status}")
            print(f"[FAIL] {name}: HTTP {status} in {elapsed*1000:.1f}ms")
            continue
        
        # Check for required content
        html = resp.text
        missing = [s for s in REQUIRED_SNIPPETS[path] if s not in html]
        if missing:
            results["warnings"].append(f"{name}: missing snippets {missing}")
            print(f"[WARN] {name}: {elapsed*1000:.1f}ms, {size_kb:.1f}KB — missing {missing}")
        else:
            print(f"[OK] {name}: {elapsed*1000:.1f}ms, {size_kb:.1f}KB")
            
    except Exception as e:
        results["errors"].append(f"{name} ({path}): {str(e)}")
        print(f"[FAIL] {name}: {str(e)}")

# Summary
print("\n" + "="*70)
print("PERFORMANCE SUMMARY")
print("="*70)

load_times = [v["load_time_ms"] for v in results["endpoints"].values() if v.get("status") == 200]
if load_times:
    print(f"Average load time: {sum(load_times)/len(load_times):.1f}ms")
    print(f"Max load time: {max(load_times):.1f}ms")
    print(f"Min load time: {min(load_times):.1f}ms")

sizes = [v["size_kb"] for v in results["endpoints"].values() if v.get("status") == 200]
if sizes:
    print(f"Average response size: {sum(sizes)/len(sizes):.1f}KB")

# Write report
Path("reports").mkdir(exist_ok=True)
with open("reports/dashboard_validation.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\nStatus: {'PASS' if not results['errors'] else 'FAIL'}")
