"""T5 other cost structures. Costs and energy at one discount rate d; LCOE = PV(costs)/PV(energy)."""
from core import *
from validate_extended import EX5
P0, Q0 = M.PV_COST, M.BATT_COST; G0 = M.gen_capex(*[B[k] for k in BK])
def gen(x, sz, d):
    p, b, k, i = sz; yr = np.arange(1, 21); df = (1 + d) ** -yr; tot = M.gen_capex(p, b, k, i) + x["fuel"] * M.DIESEL_PRICE * df.sum()
    bl = min(M.BATT_CAL_LIFE, M.BATT_CYCLES * b * (1 - M.DP.soc_min) / max(x["throughput"], 1e-9)); dl = np.clip(M.DG_LIFE_H / max(x["dg_hours"], 1e-9), 1, 1e3)
    for c, L, dec in ((b * M.BATT_COST, bl, M.TECH_DECLINE), (k * M.DG_COST, dl, 0), (i * M.INV_COST, M.INV_LIFE, 0)):
        for j in range(1, 21):
            if j * L < 20: tot += c * (1 - dec) ** (j * L) / (1 + d) ** (j * L)
    return tot
def run(name, d=0., esc=.05, pvx=1, bx=1, resid_gen=False):
    M.PV_COST, M.BATT_COST = P0 * pvx, Q0 * bx; cs = Case(); yr = np.arange(1, 21); df = (1 + d) ** -yr; bs = [B[k] for k in BK]
    en = 365 * ((1 + M.LOAD_GROWTH) ** (yr - 1) * df).sum(); g0 = gen(cs.r0, bs, d); c00 = 88680.; res = A - EX5[500][4] - (REF - G0)
    oth = EX5[500][4] - G0 + M.OM_BASE * ((1 + esc) ** yr * df).sum() + (0 if resid_gen else res * df.sum() / 20); 
    if resid_gen: g0r = res * df.sum() / 20
    else: g0r = 0
    T = g0 + g0r + oth; L = T / (en * 135); r = dict(name=name, lcoe=L, g=(g0 + g0r) / T)
    for w in ("midday", "evening"):
        ld = M.with_variability(shape(WIN[w], 40), 3)
        for c, fn in (("spare", spare), ("none", none)):
            x = fn(cs, ld, 40); sz = (*x["size"], cs.inv(cs.base + ld if c == "spare" else ld)); y = one(dispatch(cs.pv, cs.base + ld if c == "spare" else ld, *sz[:3], M.DP)); add = gen(y, sz, d) - (g0 if c == "spare" else 0)
            if resid_gen and c == "none": add += g0r * 40 / 135
            r[w + "_" + c] = 100 * ((T + add) / (en * 175) / L - 1); r[w + "_" + c + "_m"] = (add / 40) / ((g0 + g0r) / 135)
    print(f"{name:34s} LCOE {L:.3f} g {r['g']:.2f} | midday spare {r['midday_spare']:6.1f} none {r['midday_none']:6.1f} | evening spare {r['evening_spare']:6.1f} none {r['evening_none']:6.1f} | m none {r['midday_none_m']:.2f}/{r['evening_none_m']:.2f}", flush=True); return r
REF = Case().c0
J = [("as RMI", {}), ("O&M not escalating", dict(esc=0.)), ("unexplained cost is generation", dict(resid_gen=True)), ("discounted 8%", dict(d=.08)), ("discounted 20%", dict(d=.2)), ("PV and battery x2", dict(pvx=2, bx=2)), ("PV and battery x3", dict(pvx=3, bx=3)), ("x3, discounted 20%", dict(pvx=3, bx=3, d=.2))]
k = int(sys.argv[1]); save(f"t5_{k}", [run(n, **a) for n, a in J[k::4]])
