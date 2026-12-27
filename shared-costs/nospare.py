"""Trial only: LCOE change if a productive load gets NO use of spare capacity (its own least-cost PV/battery/genset), against the paper's case."""
import sys, os; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model"))
import numpy as np, pue_model_rmi as M
rec = M.reconstruct_lcoe(); A = rec["non_om_lifetime_cost"]; pv1 = M.pv_profile(*M.ABUJA, 2019); com, pue = M.load_profiles(); base = M.with_variability(com, 1); M.BASE_PEAK = base.max()
B = M.BASE_SYS; one = lambda r, i=0: {k: (v[i] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in r.items() if k != "curtail_h"}
c0 = float(M.lifetime_non_om(one(M.dispatch(pv1, base, B["pv_kwp"], B["batt_kwh"], B["diesel_kw"], M.DP)), *[B[k] for k in ("pv_kwp", "batt_kwh", "diesel_kw", "inverter_kw")])[0])
E0 = M.lifetime_kwh(M.BASE_KWH_DAY, 0); L0 = (A + M.OM_LIFETIME) / E0; print("base LCOE %.3f; generation part %.0f of %.0f = %.0f%%; generation per kWh %.3f" % (L0, c0, A + M.OM_LIFETIME, 100 * c0 / (A + M.OM_LIFETIME), c0 / E0))
def alone(load, kwh):
    pk = load.max(); g = np.meshgrid(np.linspace(0, kwh * .7, 22), np.linspace(0, kwh * 1.8, 19), np.linspace(0, pk * 1.6, 14), indexing="ij"); p, b, d = (x.ravel() for x in g)
    inv = np.full_like(p, B["inverter_kw"] * pk / M.BASE_PEAK); r = M.dispatch(pv1, load, p, b, d, M.DP); ok = M.feasible(r); c = np.where(ok, M.npc_homer(r, p, b, d, inv), np.inf); i = int(np.argmin(c)); assert ok.any()
    return float(M.lifetime_non_om(one(r, i), p[i], b[i], d[i], inv[i])[0]), (p[i], b[i], d[i])
def shape(h, k): s = np.zeros(24); s[list(h)] = k / len(h); return s
cases = [("rice mill", pue["rice_mill"], 6.2), ("oil palm", pue["oil_palm"], 20.), ("cold room", pue["cold_room"], 34.), ("5 t/day grating, midday", shape(range(10, 15), 17.5), 17.5), ("40 kWh midday", shape(range(10, 15), 40.), 40.), ("40 kWh evening", shape(range(18, 23), 40.), 40.)]
print("%-26s%8s | %9s %9s %9s | added cost spare / none | own system PV,batt,genset" % ("load", "kWh/d", "free", "spare", "no spare"))
for n, s, k in cases:
    ld = M.with_variability(s, 2); a = M.augment(pv1, base + ld, k)["non_om"] - c0; x, sysd = alone(ld, k); E = M.lifetime_kwh(M.BASE_KWH_DAY, k, True); q = lambda c: 100 * ((A + M.OM_LIFETIME + c) / E / L0 - 1)
    print("%-26s%8.1f | %8.1f%% %8.1f%% %8.1f%% | %7.0f / %7.0f | %.1f, %.1f, %.1f" % (n, k, q(0), q(a), q(x), a, x, *sysd))
