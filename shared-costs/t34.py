"""T3 growth of the other costs, T4 scale from RMI's three published sizes. Uses t1 results."""
from core import *
from validate_extended import EX5
cs = Case(); g = cs.c0 / TOTAL; kwhlife = E0 / M.BASE_KWH_DAY; t1 = json.load(open(OUT + "/t1.json")); r3 = []
print("T3 break-even: other costs' growth f*, and extra line/connection cost each load can carry before the fall is gone")
for r in t1:
    for c in ("spare", "none"):
        m, add = r["disc"]["m_" + c], r["disc"][c + "_add"]; f = (1 - g * m) / (1 - g); allow = L0 * r["kwh"] * kwhlife - add
        r3.append(dict(load=r["load"], case=c, f_star=f, allow=allow)); print(f"  {r['load']:20s}{c:6s} f*={f:.2f}  allow ${allow:,.0f} ({allow/(L0*r['kwh']*kwhlife):.0%} of LCOE0 x added kWh)")
print("T4"); S = sum((1 + M.OM_ESC) ** t for t in range(1, 21)); com = cs.base / cs.base.sum() * 365; rows = []
resid = A - EX5[500][4] - (cs.c0 - M.gen_capex(*[B[k] for k in BK]))
for n, (p, b, d, i, cap, om, lc, hg) in EX5.items():
    k = n * .27; E = M.lifetime_kwh(k, 0); gc = M.gen_capex(p, b, d, i); r = one(dispatch(cs.pv, com * k, p, b, d, M.DP)); gl = float(M.lifetime_non_om(r, p, b, d, i)[0])
    oth_cap = cap - gc; rows.append(dict(n=n, gen_capex=gc, other_capex=oth_cap, om=om, gen=gl / E, other_cap_kwh=oth_cap / E, om_kwh=om * S / E, resid_kwh=resid * cap / EX5[500][4] / E, rmi=lc))
    print(f"  {n:5d} gen capex {gc:8.0f} other capex {oth_cap:8.0f} ({oth_cap/n:.0f}/conn) O&M {om} | $/kWh: gen {gl/E:.3f} lines etc {oth_cap/E:.3f} O&M {om*S/E:.3f} unexplained {rows[-1]['resid_kwh']:.3f} sum {(gl+oth_cap+om*S)/E+rows[-1]['resid_kwh']:.3f} RMI {lc}")
N = np.array([r["n"] for r in rows]); kc, c0 = np.polyfit(N, [r["other_capex"] for r in rows], 1); ko, o0 = np.polyfit(N, [r["om"] for r in rows], 1)
print(f"  other capital = {c0:,.0f} + {kc:.0f} per connection; O&M/yr = {o0:,.0f} + {ko:.2f} per connection; fit err cap {np.abs(np.polyval([kc,c0],N)-[r['other_capex'] for r in rows]).max():.0f}, om {np.abs(np.polyval([ko,o0],N)-[r['om'] for r in rows]).max():.0f}")
oth = lambda n: c0 + kc * n + (o0 + ko * n) * S; f_hh = (kc + ko * S) * 500 / oth(500); print(f"  adding households: f = {f_hh:.2f}; fixed part of other costs = {1-f_hh:.0%}; other cost per household ${kc+ko*S:.0f} over 20 y = {(kc+ko*S)/(0.27*kwhlife):.3f} $/kWh")
for s in (.05, .1, .2, .3, .5, 1.):
    q = lambda m, f: 100 * s / (1 + s) * (g * m + (1 - g) * f - 1); print(f"  s={s:.2f}: households m=1 {q(1,f_hh):6.1f}% | machines spare m=0.2 {q(.2,0):6.1f}% | machines none m=1 {q(1,0):6.1f}% | all grow {q(1,1):5.1f}%")
for a in (.7, .8, .9): print(f"  generation cheaper with size, exponent {a}: extra fall at s=0.3 {100*.3/1.3*g*(1-((1.3**a)-1)/.3):.2f} points")
save("t34", dict(g=g, t3=r3, t4=rows, c0=c0, kc=kc, o0=o0, ko=ko, f_households=f_hh, resid=resid))
