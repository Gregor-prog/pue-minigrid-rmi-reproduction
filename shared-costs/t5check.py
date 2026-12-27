from t5b import *
M.PV_COST, M.BATT_COST = P0 * 3, Q0 * 3; d = .2; cs = Case(); ld = M.with_variability(shape(WIN["evening"], 40), 3); t = cs.base + ld
b = srch(cs.pv, cs.base, (0, 0, 0), [(90, 200, 24), (50, 110, 16)], B["inverter_kw"], d); n = srch(cs.pv, ld, (0, 0, 0), [spans(ld, 40)], cs.inv(ld), d)
def ev(load, z, inv): r = dispatch(cs.pv, load, *z, M.DP); return float(pvcost(r, *z, inv, d)[0]), float(r["fuel"][0]), float(r["dg_hours"][0]), bool(M.feasible(r)[0])
print("base", b[1], ev(cs.base, b[1], B["inverter_kw"])); print("load alone", n[1], ev(ld, n[1], cs.inv(ld))); z = tuple(np.add(b[1], n[1])); print("both sizes in one system", z, ev(t, z, cs.inv(t)))
for nm, lo in (("enlarge only", b[1]), ("sized from nothing", (0, 0, 0))):
    s = srch(cs.pv, t, lo, [(60, 150, 30), (120, 300, 45), (30, 60, 20)], cs.inv(t), d); print(nm, s[1], ev(t, s[1], cs.inv(t)), "added", round(s[0] - b[0]))
