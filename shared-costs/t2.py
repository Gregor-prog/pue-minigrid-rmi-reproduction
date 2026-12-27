from core import *
w = sys.argv[1]; cs = Case(); out = []
for k in (5, 10, 20, 40, 80, 135):
    ld = M.with_variability(shape(WIN[w], k), 3); r = dict(window=w, kwh=k, free=change(0, k))
    for ch in ("disc", "und"):
        a, x = spare(cs, ld, k, ch), none(cs, ld, k, ch)
        r[ch] = dict(spare_add=a["add"], none_add=x["add"], spare=change(a["add"], k), none=change(x["add"], k), m_spare=m_of(cs, a["add"], k), m_none=m_of(cs, x["add"], k), size_spare=a["size"], size_none=x["size"])
    out.append(r); d, u = r["disc"], r["und"]
    print(f"{w:15s}{k:4d} free {r['free']:6.1f} | spare {d['spare']:6.1f} none {d['none']:6.1f} m {d['m_spare']:.2f}/{d['m_none']:.2f} | und spare {u['spare']:6.1f} none {u['none']:6.1f} | add {d['spare_add']:.0f}/{d['none_add']:.0f} und {u['spare_add']:.0f}/{u['none_add']:.0f}", flush=True)
save("t2_" + w.replace(" ", "_"), out)
