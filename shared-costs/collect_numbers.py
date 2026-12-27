"""Collects every number the paper uses; checks the equation against the model."""
from core import *
import glob
R = lambda n: json.load(open(f"{OUT}/{n}.json")); t1 = {r["load"]: r for r in R("t1")}; t34 = R("t34"); g = t34["g"]; N = {}
eq = lambda s, g, m, f: 100 * s / (1 + s) * (g * m + (1 - g) * f - 1)
worst = 0
for r in list(t1.values()):
    for c in ("spare", "none"): worst = max(worst, abs(eq(r["kwh"] / 135, g, r["disc"]["m_" + c], 0) - r["disc"][c]))
T2 = {w: R("t2_" + w.replace(" ", "_")) for w in WIN}
for w in T2:
    for r in T2[w]:
        for c in ("spare", "none"): worst = max(worst, abs(eq(r["kwh"] / 135, g, r["disc"]["m_" + c], 0) - r["disc"][c]))
print("equation vs model, largest gap (points): %.2e" % worst); assert worst < 1e-6
print("share of the fall kept with no spare capacity"); K = {}
for n, r in t1.items(): K[n] = r["disc"]["none"] / r["disc"]["spare"]; print(f"  {n:20s} {K[n]:.0%}   of the free limit {r['disc']['none']/r['free']:.0%}")
c = R("t7_disc"); cu = R("t7_und"); print("  Chito %.0f%%; s=%.3f g=%.3f" % (100 * c["none"] / c["spare"], c["kwh"] / c["base_kwh"], c["g"]))
for w in T2: print(f"  {w:15s}", [f"{r['kwh']}: {r['disc']['none']/r['disc']['spare']:.0%}" for r in T2[w]])
print("one value m=0.8, no spare: predicted vs model")
for n, r in t1.items(): print(f"  {n:20s}{eq(r['kwh']/135, g, .8, 0):7.2f}{r['disc']['none']:7.2f}")
print(f"  Chito {eq(c['kwh']/c['base_kwh'], c['g'], .8, 0):.2f} {c['none']:.2f}")
five = [k for k in M.SHAPE_KEY if k != "cold_room"]; e = [abs(t1[k]["disc"]["spare"] - t1[k]["rmi"]) for k in five]; fl = [abs(t1[k]["disc"]["spare_flat"] - t1[k]["rmi"]) for k in five]; fr = [abs(t1[k]["free"] - t1[k]["rmi"]) for k in five]
print(f"against RMI, five loads: mean abs diff {np.mean(e):.2f} (flat {np.mean(fl):.2f}); share rule {np.mean(fr):.2f}")
for k in five + ["cold_room"]:
    l = M.RMI[k][1]; b = (100 * ((l - .005) / .565 - 1), 100 * ((l + .005) / .555 - 1)); v = t1[k]["disc"]["spare"]; print(f"  {k:14s} model {v:6.2f} flat {t1[k]['disc']['spare_flat']:6.2f} RMI {t1[k]['rmi']:6.1f} band {b[0]:.1f},{b[1]:.1f} {'in' if b[0]<=v<=b[1] else 'OUT'}  free {t1[k]['free']:.1f}/{t1[k]['free_flat']:.1f}")
S = M.OM_LIFETIME / M.OM_BASE; kl = E0 / 135
print("room for extra line/connection/O&M cost, no spare case (US$ over 20 y | per year if O&M | m of LV line at $11)")
for n, r in t1.items(): a = L0 * r["kwh"] * kl - r["disc"]["none_add"]; print(f"  {n:20s}{a:9.0f} | {a/S:6.0f} = {a/S/M.OM_BASE:.0%} of O&M | {a/11/1000:.1f} km")
for w in ("midday", "evening"):
    r = T2[w][3]; print(f"f at which the fall ends, 40 kWh/d {w}: spare {(1-g*r['disc']['m_spare'])/(1-g):.2f} none {(1-g*r['disc']['m_none'])/(1-g):.2f}")
q = t34["t4"]; d = lambda k: q[0][k] - q[2][k]; print("scale 200->1000: LCOE fall %.3f; O&M %.3f (%.0f%%), lines etc %.3f, gen %.3f" % (sum(d(k) for k in ("gen", "other_cap_kwh", "om_kwh", "resid_kwh")), d("om_kwh"), 100 * d("om_kwh") / sum(d(k) for k in ("gen", "other_cap_kwh", "om_kwh", "resid_kwh")), d("other_cap_kwh"), d("gen")))
print("RMI 200-connection LCOE if capital were $345 a connection: %.3f" % (.905 - (104378 - 69000) / M.lifetime_kwh(54, 0)))
print("generating equipment share of RMI capital: %.1f%%" % (100 * M.gen_capex(*[B[k] for k in BK]) / M.BASE_CAPEX))
ES = dict(Nigeria=(.43, .34, .30, .28, .24), Myanmar=(.46, .37, .32, .29, .26), Ethiopia=(.41, .33, .29, .27, .24), Li_ion=(.46, .36, .31, .30, .25), Global=(.53, .42, .36, .34, .28), Best=(.38, .30, .28, .26, .23), Best2030=(.29, .25, .20, .19, .16))
s1, s2 = 40 / 22 - 1, 80 / 22 - 1; print(f"ESMAP: s {s1:.2f}/{s2:.2f}, limit {eq(s1,0,0,0):.0f}/{-100*s2/(1+s2):.0f}%")
for k, v in ES.items(): a, b = v[2] / v[0] - 1, v[4] / v[0] - 1; print(f"  {k:9s} 22->40 {a:.0%} x={1+a*(1+s1)/s1:.2f} | 22->80 {b:.0%} x={1+b*(1+s2)/s2:.2f}")
for n in sorted(glob.glob(OUT + "/t5b_*.json")):
    for r in json.load(open(n)): print("  %-32s g %.2f kept midday %.0f%% evening %.0f%%" % (r["name"], r["g"], 100 * r["midday_none"] / r["midday_spare"], 100 * r["evening_none"] / r["evening_spare"]), "curt %.0f" % r["curtailed"])
