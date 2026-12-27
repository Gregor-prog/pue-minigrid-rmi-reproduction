from core import *
cs = Case(); loads = {k: (cs.pue[k], M.RMI[k][0]) for k in M.SHAPE_KEY}; loads["grating hub 5 t/day"] = (shape(WIN["midday"], 17.5), 17.5)
old = {r["case"]: r for r in json.load(open(os.path.join(MODEL, "results/results_rmi_inputs.json")))["cases"]}
print(f"base LCOE {L0:.3f}; total {TOTAL:.0f}; generation {cs.c0:.0f} = {cs.c0/TOTAL:.1%}; {cs.c0/E0:.3f} $/kWh"); out = []
for n, (s, k) in loads.items():
    ld = M.with_variability(s, 2); row = dict(load=n, kwh=k, free=change(0, k), free_flat=change(0, k, 0, False))
    for ch in ("disc", "und"):
        a, x = spare(cs, ld, k, ch), none(cs, ld, k, ch)
        row[ch] = dict(spare_add=a["add"], none_add=x["add"], spare=change(a["add"], k), none=change(x["add"], k), spare_flat=change(a["add"], k, 0, False), none_flat=change(x["add"], k, 0, False), m_spare=m_of(cs, a["add"], k), m_none=m_of(cs, x["add"], k), size_spare=a["size"], size_none=x["size"], disc_spare=a["disc"], disc_none=x["disc"])
    row["submitted"] = old.get(n, {}).get("d_pct_grow"); row["rmi"] = old.get(n, {}).get("rmi_d_pct"); out.append(row); d = row["disc"]; u = row["und"]
    print(f"{n:20s}{k:5.1f} rmi {row['rmi'] or 0:6.1f} sub {row['submitted'] or 0:6.2f} | free {row['free']:6.2f} spare {d['spare']:6.2f} none {d['none']:6.2f} | und: spare {u['spare']:6.2f} none {u['none']:6.2f} | add {d['spare_add']:7.0f}/{d['none_add']:7.0f} und {u['spare_add']:7.0f}/{u['none_add']:7.0f} | m {d['m_spare']:.2f}/{d['m_none']:.2f}", flush=True)
save("t1", out)
