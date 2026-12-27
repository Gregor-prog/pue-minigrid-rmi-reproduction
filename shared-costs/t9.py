"""T9 rebuild Farthing et al. (2023) from their Table 5 medians and Table 10 prices; then hold set-up and labour costs fixed."""
import json, numpy as np, os
yr = np.arange(1, 21); d = .15; DF = (1 + d) ** -yr
C = dict(  # pv kW, batt kWh, batt inverter kW, gen kW, kWh/yr, peak kW, LCOE, renewable share, distribution $/household
 Zambia=dict(pop=2838, hh=5, fuel=1.16, inf=.157, s={1: (88, 304, 44, 33, 110936, 33, 1.21, .94, 120), 2: (102, 348, 51, 38, 131272, 38, 1.22, .93, 132), 3: (100, 350, 50, 33, 123073, 33, 1.18, .94, 132)}),
 Kenya=dict(pop=23534, hh=3.6, fuel=.82, inf=.054, s={1: (170, 268, 62, 371, 1173747, 371, .83, .18, 120), 2: (254, 494, 101, 660, 1667432, 660, .84, .19, 132), 3: (205, 334, 70, 371, 1362859, 371, .79, .19, 132)}))
def cost(c, x, peak):
    pv, b, bi, g, kwh, pk, _, re, dist = x; esc = ((1 + c["inf"]) ** yr * DF).sum(); r10 = (1 + d) ** -10
    gen_kwh = kwh * (1 - re); gen = pv * 1600 + b * 350 * (1 + r10) + bi * (600 + 300 * r10) + g * 500 * (1 + r10) + (pv * 32 + gen_kwh * .025 + gen_kwh / 10 * 3.785 * c["fuel"]) * esc
    return dict(generation=gen, network=c["pop"] / c["hh"] * dist, setup=1000 * peak, labour=400 * peak * esc)
out = {}
for n, c in C.items():
    r1 = None
    for k, x in c["s"].items():
        E = x[4] * DF.sum(); a = cost(c, x, x[5]); L = sum(a.values()) / E; f = cost(c, x, c["s"][1][5]); LF = sum(f.values()) / E
        if k == 1: r1, a1, E1 = L, a, x[4]
        s = x[4] / E1 - 1; oth = lambda q: sum(q.values()) - q["generation"]; g = a1["generation"] / sum(a1.values())
        row = dict(rebuilt=L, theirs=x[6], err=100 * (L / x[6] - 1), change=100 * (L / r1 - 1), their_change=100 * (x[6] / c["s"][1][6] - 1), fixed_change=100 * (LF / r1 - 1), s=s, g=g, limit=-100 * s / (1 + s))
        if s: row.update(m=(a["generation"] / a1["generation"] - 1) / s, f=(oth(a) / oth(a1) - 1) / s, f_fixed=(oth(f) / oth(a1) - 1) / s)
        out[f"{n}{k}"] = row; print(n, k, {i: round(v, 3) for i, v in row.items()}, {i: round(v / E, 3) for i, v in a.items()})
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/t9.json"), "w"), indent=1)
