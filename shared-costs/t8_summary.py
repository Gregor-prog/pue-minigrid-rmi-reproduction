"""Medians and ranges over the 25 runs of t8.py -> results/t8_summary.json (Table 1). Order in lists: min, median, max."""
import json, glob, os, statistics as S
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); rows = []; out = {}
KWH = {"rice_mill": 6.2, "oil_palm": 20.0, "cold_room": 34.0, "grating hub": 17.5}
for f in sorted(glob.glob(R + "/t8_20*.json")): rows += json.load(open(f))
runs = {(r["load"], r["year"], r["seed"]): r for r in rows}; f3 = lambda v: [min(v), S.median(v), max(v)]
for n, k in KWH.items():
    q = [r for x, r in runs.items() if x[0] == n]
    out[n] = dict(n=len(q), spare=f3([r["spare"] for r in q]), none=f3([r["none"] for r in q]), kept=f3([100 * r["none"] / r["spare"] for r in q]), free=100 * (135 / (135 + k) - 1))
json.dump(out, open(R + "/t8_summary.json", "w"), indent=1); print(json.dumps(out, indent=1))
