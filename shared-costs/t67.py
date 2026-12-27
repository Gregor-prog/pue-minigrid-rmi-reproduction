"""T6 whole system sized from nothing; T7 Chito with no spare capacity."""
from core import *
which = sys.argv[1]
if which == "6":
    cs = Case(); N = TOTAL - cs.c0; s0 = (100, 220, 25); b = search(cs.pv, cs.base, (0, 0, 0), s0, B["inverter_kw"], rounds=5); T0 = N + b["cost"]; print(f"own least-cost base {b['size']} gen {b['cost']:.0f} curtailed {b['curtailed']:.0f} kWh/d LCOE {T0/E0:.3f}"); out = [dict(load="base", **b)]
    L = [("rice_mill", cs.pue["rice_mill"], 6.2, 2), ("oil_palm", cs.pue["oil_palm"], 20., 2), ("cold_room", cs.pue["cold_room"], 34., 2), ("grating hub", shape(WIN["midday"], 17.5), 17.5, 2), ("40 midday", shape(WIN["midday"], 40), 40., 3), ("40 evening", shape(WIN["evening"], 40), 40., 3)]
    for n, s, k, sd in L:
        t = cs.base + M.with_variability(s, sd); x = search(cs.pv, t, (0, 0, 0), (140, 320, 40), cs.inv(t), rounds=5); c = 100 * ((N + x["cost"]) / M.lifetime_kwh(135, k, True) / (T0 / E0) - 1); m = ((x["cost"] - b["cost"]) / k) / (b["cost"] / 135); out.append(dict(load=n, kwh=k, change=c, m=m, **x)); print(f"  {n:12s} {c:6.2f}%  m {m:.2f} free {change(0,k):.2f}  size {np.round(x['size'],1)}", flush=True)
    save("t6", out)
else:
    from validate_extended import CHITO, CHITO_LOC, KVA_TO_KW
    raw = json.load(open(M.SRC))["ex25_chito_kw"]; com = np.array(raw["right|(0.475, 0.794, 0.928)|75|ribbon"], float); both = np.array(raw["right|(0.0, 0.236, 0.402)|73|ribbon"], float)
    com[0], both[0] = (com[23] + com[1]) / 2, (both[23] + both[1]) / 2; pue = np.clip(both - com, 0, None); pv = pv_profile(*CHITO_LOC, 2019); p, b, kva, cap, _ = CHITO["baseline_optimised"]; d = kva * KVA_TO_KW
    lc = M.with_variability(com, 11); lp = M.with_variability(pue, 12); k = pue.sum(); e0 = M.lifetime_kwh(com.sum(), 0); T = .44 * e0; ib = 1.55 * lc.max(); base = float(M.lifetime_non_om(one(dispatch(pv, lc, p, b, d, M.DP)), p, b, d, ib)[0]); sp = spans(lp, k)
    a = search(pv, lc + lp, (p, b, d), sp, 1.55 * (lc + lp).max()); x = search(pv, lp, (0, 0, 0), sp, 1.55 * lp.max()); e1 = M.lifetime_kwh(com.sum(), k, True); q = lambda c: 100 * ((T + c) / e1 / .44 - 1)
    o = dict(kwh=k, base_kwh=com.sum(), g=base / T, free=q(0), spare=q(a["cost"] - base), none=q(x["cost"]), spare_add=a["cost"] - base, none_add=x["cost"], size_spare=a["size"], size_none=x["size"], m_spare=(a["cost"] - base) / (e1 - e0) / (base / e0), m_none=x["cost"] / (e1 - e0) / (base / e0)); print("Chito", {i: (round(v, 3) if isinstance(v, float) else v) for i, v in o.items()}); save("t7", o)
