"""T6/T7 settled: same yardstick for choosing and reporting, several starts, finer grid."""
from core import *
w = sys.argv[1]; ch = sys.argv[2]
def multi(pv, load, lo, spans_, inv):
    return min((search(pv, load, lo, s, inv, ch, rounds=5, n=(9, 9, 7)) for s in spans_), key=lambda x: x["key"])
if w == "6":
    cs = Case(); N = TOTAL - cs.c0; S = [(90, 200, 24), (130, 260, 32)]
    b = multi(cs.pv, cs.base, (0, 0, 0), S, B["inverter_kw"]); T0 = N + b["cost"]; o = [dict(load="base", **b)]; print("base", np.round(b["size"], 1), round(b["cost"]), "LCOE %.3f" % (T0 / E0), "curtailed %.0f" % b["curtailed"])
    for n, s, k, sd in [("rice_mill", cs.pue["rice_mill"], 6.2, 2), ("oil_palm", cs.pue["oil_palm"], 20., 2), ("cold_room", cs.pue["cold_room"], 34., 2), ("grating hub", shape(WIN["midday"], 17.5), 17.5, 2), ("40 evening", shape(WIN["evening"], 40), 40., 3)]:
        t = cs.base + M.with_variability(s, sd); x = multi(cs.pv, t, (0, 0, 0), S, cs.inv(t)); c = 100 * ((N + x["cost"]) / M.lifetime_kwh(135, k, True) / (T0 / E0) - 1)
        o.append(dict(load=n, kwh=k, change=c, m=((x["cost"] - b["cost"]) / k) / (b["cost"] / 135), key_diff=x["key"] - b["key"], **x)); print(f" {n:12s}{c:7.2f}% m {o[-1]['m']:.2f} {np.round(x['size'],1)}", flush=True)
    save("t6_" + ch, o)
else:
    from validate_extended import CHITO, CHITO_LOC, KVA_TO_KW
    raw = json.load(open(M.SRC))["ex25_chito_kw"]; com = np.array(raw["right|(0.475, 0.794, 0.928)|75|ribbon"], float); both = np.array(raw["right|(0.0, 0.236, 0.402)|73|ribbon"], float)
    com[0], both[0] = (com[23] + com[1]) / 2, (both[23] + both[1]) / 2; pue = np.clip(both - com, 0, None); pv = pv_profile(*CHITO_LOC, 2019); p, b, kva, cap, _ = CHITO["baseline_optimised"]; d = kva * KVA_TO_KW
    lc = M.with_variability(com, 11); lp = M.with_variability(pue, 12); k = pue.sum(); e0 = M.lifetime_kwh(com.sum(), 0); e1 = M.lifetime_kwh(com.sum(), k, True); T = .44 * e0; ib = 1.55 * lc.max(); r = one(dispatch(pv, lc, p, b, d, M.DP)); base = float(M.lifetime_non_om(r, p, b, d, ib)[0]); bd = float(M.npc_homer(r, p, b, d, ib))
    a = multi(pv, lc + lp, (p, b, d), [(60, 150, 30), (30, 80, 20)], 1.55 * (lc + lp).max()); x = multi(pv, lp, (0, 0, 0), [spans(lp, k), (60, 120, 25)], 1.55 * lp.max()); q = lambda c: 100 * ((T + c) / e1 / .44 - 1)
    o = dict(kwh=k, base_kwh=com.sum(), g=base / T, free=q(0), spare=q(a["cost"] - base), none=q(x["cost"]), spare_add=a["cost"] - base, none_add=x["cost"], disc_spare=a["disc"] - bd, disc_none=x["disc"], size_spare=a["size"], size_none=x["size"]); print("Chito", ch, {i: (np.round(v, 1) if not isinstance(v, str) else v) for i, v in o.items()}); save("t7_" + ch, o)
