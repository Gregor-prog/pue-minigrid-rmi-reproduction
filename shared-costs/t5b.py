"""T5 redone: each cost set gets its own least-cost base system; the same discount rate chooses and reports."""
from core import *
from validate_extended import EX5
P0, Q0 = M.PV_COST, M.BATT_COST; G0 = M.gen_capex(*[B[k] for k in BK]); yr = np.arange(1, 21); REF = Case().c0; RES = A - EX5[500][4] - (REF - G0)
def pvcost(x, p, b, k, i, d):
    p, b, k, i = (np.atleast_1d(np.asarray(v, float)) for v in (p, b, k, i)); df = (1 + d) ** -yr
    tot = M.gen_capex(p, b, k, i) + x["fuel"] * M.DIESEL_PRICE * df.sum()
    bl = np.minimum(M.BATT_CAL_LIFE, M.BATT_CYCLES * b * (1 - M.DP.soc_min) / np.maximum(x["throughput"], 1e-9)); dl = np.clip(M.DG_LIFE_H / np.maximum(x["dg_hours"], 1e-9), 1, 1e3)
    for c, L, dec in ((b * M.BATT_COST, bl, M.TECH_DECLINE), (k * M.DG_COST, dl, 0), (i * M.INV_COST, np.full_like(i, M.INV_LIFE), 0)):
        for j in range(1, 21): t = j * L; tot = tot + np.where(t < 20, c * ((1 - dec) / (1 + d)) ** np.minimum(t, 20), 0)
    return tot
def srch(pv, load, lo, spans_, inv, d):
    best = None
    for sp in spans_:
        lo = np.array(lo, float); a, b = lo.copy(), lo + np.array(sp, float); n = (9, 9, 7); bb = None
        for _ in range(4):
            g = np.meshgrid(*[np.linspace(a[j], b[j], n[j]) for j in range(3)], indexing="ij"); p, q, k = (x.ravel() for x in g); r = dispatch(pv, load, p, q, k, M.DP)
            c = np.where(M.feasible(r), pvcost(r, p, q, k, np.full_like(p, inv), d), np.inf); i = int(np.argmin(c)); assert np.isfinite(c[i])
            if bb is None or c[i] < bb[0]: bb = (float(c[i]), (float(p[i]), float(q[i]), float(k[i])), float(r["curtailed"][i]) / 365)
            st = (b - a) / (np.array(n) - 1); x = np.array(bb[1]); a, b = np.maximum(lo, x - 1.5 * st), x + 1.5 * st
        if best is None or bb[0] < best[0]: best = bb
    return best
def run(name, d=0., esc=.05, pvx=1, bx=1, resid_gen=False, kwh=40):
    M.PV_COST, M.BATT_COST = P0 * pvx, Q0 * bx; cs = Case(); df = (1 + d) ** -yr; en = 365 * ((1 + M.LOAD_GROWTH) ** (yr - 1) * df).sum()
    b = srch(cs.pv, cs.base, (0, 0, 0), [(90, 200, 24), (50, 110, 16)], B["inverter_kw"], d); res = RES * df.sum() / 20
    G = b[0] + (res if resid_gen else 0); oth = EX5[500][4] - G0 + M.OM_BASE * ((1 + esc) ** yr * df).sum() + (0 if resid_gen else res); T = G + oth; L = T / (en * 135)
    r = dict(name=name, lcoe=L, g=G / T, base=b[1], curtailed=b[2], free=100 * (135 / (135 + kwh) - 1))
    for w in ("midday", "evening"):
        ld = M.with_variability(shape(WIN[w], kwh), 3); t = cs.base + ld
        s = srch(cs.pv, t, b[1], [spans(ld, kwh), (15, 30, 14)], cs.inv(t), d)[0] - b[0]; n = srch(cs.pv, ld, (0, 0, 0), [spans(ld, kwh)], cs.inv(ld), d)[0] + (res * kwh / 135 if resid_gen else 0)
        for c, add in (("spare", s), ("none", n)): r[f"{w}_{c}"] = 100 * ((T + add) / (en * (135 + kwh)) / L - 1); r[f"{w}_{c}_m"] = (add / kwh) / (G / 135)
    print(f"{name:32s} LCOE {L:.3f} g {r['g']:.2f} base {np.round(b[1],0)} | midday spare {r['midday_spare']:6.1f} none {r['midday_none']:6.1f} | evening spare {r['evening_spare']:6.1f} none {r['evening_none']:6.1f} | m none {r['midday_none_m']:.2f}/{r['evening_none_m']:.2f}", flush=True); return r
J = [("RMI's accounting", {}), ("O&M not escalating", dict(esc=0.)), ("Unexplained cost is generation", dict(resid_gen=True)), ("Discounted at 8%", dict(d=.08)), ("Discounted at 20%", dict(d=.2)), ("PV and battery prices x2", dict(pvx=2, bx=2)), ("PV and battery prices x3", dict(pvx=3, bx=3)), ("Prices x3, discounted at 20%", dict(pvx=3, bx=3, d=.2))]
if __name__ == "__main__":
    k = int(sys.argv[1]); save(f"t5b_{k}", [run(n, **a) for n, a in J[k::4]])
