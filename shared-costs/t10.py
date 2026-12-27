"""T10 seasonal loads. usage: t10.py rice_mill|oil_palm|cold_room|hub|squeeze|grow|grow3 a|b|c (part) [und] [dull]   (rules in PLAN.md)"""
from core import *
import t5b
DAYS = {3: 91, 6: 182, 9: 274, 12: 365}
def season(load, cs, n, sunny=True):
    """Keep the load on in the sunniest (or least sunny) run of n months, off in the rest."""
    d = DAYS[n]; day = np.asarray(cs.pv).reshape(365, 24).sum(1); w = np.array([np.roll(day, -i)[:d].sum() for i in range(365)])
    i = int(w.argmax() if sunny else w.argmin()); on = np.zeros(365); on[(i + np.arange(d)) % 365] = 1
    return (load.reshape(365, 24) * on[:, None]).ravel(), i, w[i] / d
CH = "und" if "und" in sys.argv else "disc"; DULL = "dull" in sys.argv
def row(cs, ld, avg, day_kwh):
    out = dict(limit=change(0, avg), kwh_working_day=day_kwh, kwh_avg=avg)
    for c, fn in (("spare", spare), ("none", none)):
        x = fn(cs, ld, day_kwh, CH); out[c] = change(x["add"], avg); out["m_" + c] = m_of(cs, x["add"], avg); out["size_" + c] = x["size"]; out["genset_" + c] = x["genset"]
    out["kept"] = out["none"] / out["limit"]; return out
def show(t, r): print(f"{t:34s} limit {r['limit']:6.1f} spare {r['spare']:6.1f} none {r['none']:6.1f} kept {r['kept']:.0%} | m {r['m_spare']:.2f}/{r['m_none']:.2f} | size none {np.round(r['size_none'],1)} genset kWh {r['genset_none']:.0f}", flush=True)
if __name__ == "__main__":
    w = sys.argv[1]; out = []; cs = Case()
    L = {"rice_mill": (cs.pue["rice_mill"], 6.2), "oil_palm": (cs.pue["oil_palm"], 20.), "cold_room": (cs.pue["cold_room"], 34.), "hub": (shape(WIN["midday"], 17.5), 17.5)}
    if w in L or w == "squeeze":
        for n in ((12, 9) if "a" in sys.argv else (6,) if "b" in sys.argv else (3,)):
            for sunny in ((True,) if n == 12 else (True, False)):
                s, k = L.get(w, (None, None)) if w in L else (shape(WIN["midday"], 40 * 365 / DAYS[n]), 40 * 365 / DAYS[n])
                ld, i, sun = season(M.with_variability(s, 3), cs, n, sunny); r = row(cs, ld, k * DAYS[n] / 365, k); r.update(load=w, months=n, sunny=sunny, start_day=i, sun=float(sun)); out.append(r); show(f"{w} {n} months {'sunny' if sunny else 'dull'}", r)
    elif w == "grow":
        for k in ((20, 40, 80) if "a" in sys.argv else (160, 320, 640)):
            ld, i, _ = season(M.with_variability(shape(WIN["midday"], k), 3), cs, 3, not DULL); r = row(cs, ld, k * 91 / 365, k); r.update(load=w); out.append(r); show(f"grow {k} kWh/working day", r)
    else:  # prices x3, base system sized again, undiscounted for both choosing and reporting (as in t5b)
        M.PV_COST, M.BATT_COST = t5b.P0 * 3, t5b.Q0 * 3; yr = t5b.yr; en = 365 * ((1 + M.LOAD_GROWTH) ** (yr - 1)).sum()
        b = t5b.srch(cs.pv, cs.base, (0, 0, 0), [(90, 200, 24), (50, 110, 16)], B["inverter_kw"], 0.); G = b[0]
        oth = t5b.EX5[500][4] - t5b.G0 + M.OM_BASE * (1.05 ** yr).sum() + t5b.RES; T = G + oth; L1 = T / (en * 135); print("g", G / T, "LCOE", L1)
        for k in ((20, 40, 80) if "a" in sys.argv else (160, 320, 640)):
            ld, i, _ = season(M.with_variability(shape(WIN["midday"], k), 3), cs, 3, not DULL); avg = k * 91 / 365; t = cs.base + ld; r = dict(load=w, g=G / T, kwh_working_day=k, limit=100 * (135 / (135 + avg) - 1))
            s = t5b.srch(cs.pv, t, b[1], [spans(ld, k), (k * .35 + 10, k * .5 + 10, ld.max() * 1.2 + 4)], cs.inv(t), 0.); n = t5b.srch(cs.pv, ld, (0, 0, 0), [spans(ld, k)], cs.inv(ld), 0.)
            for c, add, z in (("spare", s[0] - b[0], s[1]), ("none", n[0], n[1])): r[c] = 100 * ((T + add) / (en * (135 + avg)) / L1 - 1); r["m_" + c] = add / avg / (G / 135); r["size_" + c] = z
            r["kept"] = r["none"] / r["limit"]; r["genset_none"] = float("nan"); out.append(r); show(f"x3 {k} kWh/working day", r)
    save("t10_" + "_".join(sys.argv[1:]), out)
