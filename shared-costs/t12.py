"""T12: share of the other costs that must be tied to plant size (PV + genset kW) for the fall in LCOE to end. Uses T10 results."""
import json, os, statistics
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); g = json.load(open(R + "/t34.json"))["g"]; K0 = 52.9 + 16; out = []
for y in ("", "_und"):
    for w in ("rice_mill", "hub", "oil_palm", "cold_room"):
        for q in "abc":
            for r in json.load(open(f"{R}/t10_{w}_{q}{y}.json")):
                s = r["kwh_avg"] / 135; cap = (r["size_none"][0] + r["size_none"][2]) / K0; X = (1 - g * r["m_none"]) / (1 - g) / (cap / s)
                ch = lambda x: 100 * s / (1 + s) * (g * r["m_none"] + (1 - g) * x * cap / s - 1)
                out.append(dict(rule=y or "disc", load=w, months=r["months"], sunny=r["sunny"], s=s, added_kw=cap * K0, share=X, change_25=ch(.25), change_50=ch(.5), change_100=ch(1), check=ch(0) - r["none"]))
json.dump(out, open(R + "/t12.json", "w"), indent=1); print("g", g, "max check gap", max(abs(o["check"]) for o in out))
for y in ("disc", "_und"):
    for n in (12, 9, 6, 3):
        v = [o for o in out if o["rule"] == y and o["months"] == n]; print(y, n, "share that ends the fall %.0f%%-%.0f%%" % (100 * min(o["share"] for o in v), 100 * max(o["share"] for o in v)), [f"{o['load']}{'S' if o['sunny'] else 'D'} {o['share']:.2f} kW {o['added_kw']:.1f} | {o['change_25']:.1f} {o['change_50']:.1f}" for o in v])
