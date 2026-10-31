"""Figures for the paper and the graphical abstract -> ../figures/ (PNG 300 dpi + PDF).

Run after pue_model_rmi.py, pue_model_rmi.py --cassava, validate_extended.py and sensitivity.py.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

import pue_model_rmi as M
from pue_model import dispatch, pv_profile

R = M.HERE / "results"
OUT = M.HERE.parent / "figures"
OUT.mkdir(exist_ok=True)

# palette (validated reference palette, light mode) + neutral ink
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
MM = 1 / 25.4

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight", "lines.linewidth": 1.6,
})

NAMES = {"wet_grinder": "Wet grinder", "e_two_wheeler": "E2W", "hammer_mill": "Hammer mill",
         "rice_mill": "Rice mill", "oil_palm": "Oil palm", "cold_room": "Cold room"}


def save(fig, name):
    fig.savefig(OUT / f"{name}.png")
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("saved", name)


def load():
    main = json.load(open(R / "results_rmi_inputs.json"))
    ext = json.load(open(R / "validation_extended.json"))
    cas = json.load(open(R / "cassava_rmi_inputs.json"))
    sens = json.load(open(R / "sensitivity.json")) if (R / "sensitivity.json").exists() else None
    return main, ext, cas, sens


# ------------------------------------------------------------------ Fig 1 method
def fig_method():
    fig, ax = plt.subplots(figsize=(190 * MM, 62 * MM))
    ax.set_axis_off()
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 34)

    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                                    fc=color + "1f", ec=color, lw=1.0))
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="top", fontsize=8, weight="bold", color=INK)
        ax.text(x + w / 2, y + h - 6.4, body, ha="center", va="top", fontsize=6.2, color=INK2, linespacing=1.35)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.0))

    box(1, 19, 22, 14, "RMI (2024) report", "Charts → hourly loads\nApp. A → costs, settings\nApp. B → LCOE sensitivities", ORANGE)
    box(1, 1, 22, 14, "PVGIS", "Hourly PV output per kWp\nAbuja and Chito", ORANGE)
    box(27, 19, 21, 14, "Accounting", "Reconstruct RMI LCOE\nfrom Appendix B\n(undiscounted; ±$0.004)", BLUE)
    box(27, 1, 21, 14, "Hourly dispatch", "8,760 h load following\n+ operating reserve\n→ curtailment, fuel", BLUE)
    box(52, 8, 21, 18, "Surplus absorption", "Add PUE load\nabsorb curtailed PV\nleast-cost augmentation\n(0% shortage)", BLUE)
    box(77, 19, 22, 14, "Tests (no fitting)", "6 single-PUE cases\n200/1,000 connections\nChito multi-PUE", AQUA)
    box(77, 1, 22, 14, "Applications", "Consistency check\n(cold room)\nCassava grating", AQUA)
    arrow(23.6, 26, 26.4, 26)
    arrow(23.6, 8, 26.4, 8)
    arrow(12, 18.6, 30, 15.6)
    arrow(48.6, 26, 51.6, 21)
    arrow(48.6, 8, 51.6, 13)
    arrow(73.6, 19, 76.4, 25)
    arrow(73.6, 15, 76.4, 9)
    save(fig, "fig1_method")


# ------------------------------------------------------------------ Fig 2 mechanism
def fig_mechanism():
    pv1 = pv_profile(*M.ABUJA, 2019)
    community, _ = M.load_profiles()
    base = M.with_variability(community, seed=1)
    r = dispatch(pv1, base, 52.9, 112.0, 16.0, M.DP, keep_curtail=True)
    h = np.arange(24)
    load_d = base.reshape(365, 24).mean(0)
    pv_d = (pv1 * 52.9).reshape(365, 24).mean(0)
    cur_d = r["curtail_h"][:, 0].reshape(365, 24).mean(0)
    fig, ax = plt.subplots(figsize=(90 * MM, 62 * MM))
    ax.fill_between(h, 0, pv_d, step="mid", color=YELLOW, alpha=0.18, lw=0)
    ax.plot(h, pv_d, drawstyle="steps-mid", color=YELLOW, lw=1.4, label="PV output (52.9 kWp)")
    ax.fill_between(h, pv_d - cur_d, pv_d, step="mid", color=MUTED, alpha=0.35, lw=0, label="Curtailed PV")
    ax.plot(h, load_d, drawstyle="steps-mid", color=BLUE, lw=1.8, label="Community load (500 connections)")
    ax.set_xlim(-0.5, 23.5)
    ax.set_xticks(range(0, 24, 3), [f"{x:02d}:00" for x in range(0, 24, 3)])
    ax.set_ylabel("Average power (kW)")
    ax.set_ylim(0, None)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=7)
    ax.text(12, pv_d.max() * 0.55, f"≈{cur_d.sum():.0f} kWh/day\ncurtailed", ha="center", fontsize=7, color=INK2)
    save(fig, "fig3_mechanism")


# ------------------------------------------------------------------ Fig 3 PUE profiles
def fig_profiles():
    _, pue = M.load_profiles()
    fig, axs = plt.subplots(2, 3, figsize=(190 * MM, 76 * MM), sharex=True, layout="constrained")
    h = np.arange(24)
    for ax, (k, name) in zip(axs.ravel(), NAMES.items()):
        p = pue[k]
        ax.fill_between(h, 0, p, step="mid", color=BLUE, alpha=0.15, lw=0)
        ax.plot(h, p, drawstyle="steps-mid", color=BLUE, lw=1.4)
        ax.axvspan(17.5, 21.5, color=MUTED, alpha=0.10, lw=0)
        ax.set_title(f"{name} — {M.RMI[k][0]:g} kWh/day", loc="left")
        ax.set_ylim(0, p.max() * 1.25)
        ax.set_xlim(-0.5, 23.5)
        ax.set_xticks(range(0, 24, 6), [f"{x:02d}:00" for x in range(0, 24, 6)])
    for ax in axs[:, 0]:
        ax.set_ylabel("kW")
    axs[0, 0].text(19.5, axs[0, 0].get_ylim()[1] * 0.9, "evening\npeak", ha="center", va="top", fontsize=6.5, color=INK2)
    save(fig, "fig2_pue_profiles")


# ------------------------------------------------------------------ Fig 4 validation
def fig_validation(main, ext):
    cases = main["cases"]
    x = np.array([c["kwh_day"] for c in cases])
    y = np.array([c["rmi_d_pct"] for c in cases])
    lin = np.array([(np.delete(x, j) @ np.delete(y, j)) / (np.delete(x, j) @ np.delete(x, j)) * x[j] for j in range(6)])
    fig, (a, b) = plt.subplots(1, 2, figsize=(190 * MM, 82 * MM), gridspec_kw=dict(width_ratios=[1.35, 1]))
    lo = np.array([c["rmi_band"][0] for c in cases])
    hi = np.array([c["rmi_band"][1] for c in cases])
    model = np.array([c["d_pct_grow"] for c in cases])
    ch = ext["chito"]["prediction"]["grows"]["d_pct"]
    rmi_ch, ch_band = 100 * (0.35 / 0.44 - 1), (100 * (0.345 / 0.445 - 1), 100 * (0.355 / 0.435 - 1))
    lin_ch = -29.1
    lim = (-31, 3)
    a.plot(lim, lim, color=MUTED, lw=0.9, ls="--", zorder=1)
    a.errorbar(y, model, xerr=[y - lo, hi - y], fmt="none", ecolor=ORANGE, elinewidth=1.0, capsize=2, zorder=2)
    a.errorbar([rmi_ch], [ch], xerr=[[rmi_ch - ch_band[0]], [ch_band[1] - rmi_ch]], fmt="none", ecolor=ORANGE, elinewidth=1.0, capsize=2)
    a.scatter(y, model, marker="o", s=30, color=BLUE, edgecolor="white", lw=0.8, zorder=4, label="This model")
    a.scatter([rmi_ch], [ch], marker="D", s=30, color=BLUE, edgecolor="white", lw=0.8, zorder=4, label="This model, Chito (multi-PUE)")
    a.plot([], [], color=ORANGE, lw=1.0, label="RMI value ± rounding")
    a.annotate("Cold room", (y[-1], model[-1]), xytext=(-20, 8), textcoords="offset points", fontsize=7, color=INK2,
               arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))
    a.annotate("Chito", (rmi_ch, ch), xytext=(10, 8), textcoords="offset points", fontsize=7, color=INK2)
    a.annotate("Oil palm", (y[4], model[4]), xytext=(8, -12), textcoords="offset points", fontsize=7, color=INK2)
    a.set_xlim(lim)
    a.set_ylim(lim)
    a.set_aspect("equal")
    a.set_xlabel("RMI (HOMER) LCOE change (%)")
    a.set_ylabel("Predicted LCOE change (%)")
    a.set_title("(a) LCOE change from adding PUE", loc="left")
    a.legend(loc="upper left", fontsize=6.8)

    rows = ext["exhibit5"]
    n = [r["connections"] for r in rows]
    xi = np.arange(len(n))
    w = 0.36
    b.bar(xi - w / 2, [r["rmi"] for r in rows], w, color=ORANGE, label="RMI (HOMER)")
    b.bar(xi + w / 2, [r["pred_resid"] for r in rows], w, color=BLUE, label="This model")
    for i, r in enumerate(rows):
        b.text(i - w / 2, r["rmi"] + 0.015, f"{r['rmi']:.2f}", ha="center", fontsize=7, color=INK2)
        b.text(i + w / 2, r["pred_resid"] + 0.015, f"{r['pred_resid']:.3f}", ha="center", fontsize=7, color=INK2)
    b.set_xticks(xi, [f"{c:,}" + ("\n(calibration)" if c == 500 else "") for c in n])
    b.set_xlabel("Connections")
    b.set_ylabel("LCOE (US$/kWh)")
    b.set_ylim(0, 1.05)
    b.grid(axis="x", visible=False)
    b.set_title("(b) Absolute LCOE by system size", loc="left")
    b.legend(loc="upper right")
    save(fig, "fig4_validation")


# ------------------------------------------------------------------ Fig 5 attainability
def fig_attainability(main):
    rec = M.reconstruct_lcoe()
    total = rec["non_om_lifetime_cost"] + M.OM_LIFETIME
    e0 = M.lifetime_kwh(M.BASE_KWH_DAY, 0)
    cases = main["cases"]
    fig, ax = plt.subplots(figsize=(140 * MM, 70 * MM))
    yy = np.arange(len(cases))[::-1]
    for yi, c in zip(yy, cases):
        mx = 100 * (e0 / M.lifetime_kwh(M.BASE_KWH_DAY, c["kwh_day"], True) - 1)
        ax.barh(yi, mx, height=0.5, color=MUTED, alpha=0.30, lw=0)
        ax.plot([mx, mx], [yi - 0.25, yi + 0.25], color=MUTED, lw=1.2)
        ax.scatter(c["rmi_d_pct"], yi, marker="D", s=30, color=ORANGE, zorder=3)
        ax.scatter(c["d_pct_grow"], yi, marker="o", s=30, color=BLUE, edgecolor="white", lw=0.8, zorder=4)
    ax.set_yticks(yy, [NAMES[c["case"]] for c in cases])
    ax.set_xlim(-27, 1)
    ax.set_xlabel("LCOE change (%)")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color=MUTED, alpha=0.30, label="Attainable even if PUE energy were free"),
                       Line2D([], [], marker="D", ls="", color=ORANGE, label="RMI reported"),
                       Line2D([], [], marker="o", ls="", color=BLUE, label="This model")],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=7)
    ax.text(-8.5, yy[-1], "RMI −25% lies outside the\nattainable range (max −20.1%)", va="center", ha="center",
            fontsize=7, color=INK2)
    save(fig, "fig5_attainability")


# ------------------------------------------------------------------ Fig 6 cassava
def fig_cassava(cas):
    fig, axs = plt.subplots(1, 3, figsize=(190 * MM, 72 * MM), sharey=True)
    wins = [("morning_07_11", "Morning 07–11", AQUA), ("midday_10_15", "Midday 10–15", BLUE),
            ("evening_15_19", "Late afternoon 15–19", ORANGE)]
    for ax, (g, title) in zip(axs, [("small_0.75kW", "(a) 3.0 kWh/t — lower bound"),
                                     ("nigeria_5kW", "(b) 3.5 kWh/t — surveyed grater"),
                                     ("nigeria_5kW_full", "(c) 5.0 kWh/t — full rating")]):
        rows = [r for r in cas if r["grater"] == g]
        ts = sorted({r["tonnes_day"] for r in rows})
        xi = np.arange(len(ts))
        w = 0.26
        for j, (wk, wl, col) in enumerate(wins):
            v = [next(r["d_pct_grow"] for r in rows if r["tonnes_day"] == t and r["window"] == wk) for t in ts]
            ax.bar(xi + (j - 1) * w, v, w * 0.92, color=col, label=wl)
            if wk == "midday_10_15":
                for xx, vv in zip(xi, v):
                    ax.text(xx, vv - 0.4, f"{vv:.1f}", ha="center", va="top", fontsize=6.8, color=INK2)
        kwh = [next(r["kwh_day"] for r in rows if r["tonnes_day"] == t) for t in ts]
        ax.set_xticks(xi, [f"{t:g} t/day\n{k:.1f} kWh/d" for t, k in zip(ts, kwh)], fontsize=7)
        ax.set_title(title, loc="left")
        ax.grid(axis="x", visible=False)
        ax.axhline(0, color=MUTED, lw=0.8)
    axs[0].set_ylabel("LCOE change (%)")
    axs[0].set_ylim(-17.5, 0.5)
    axs[0].legend(loc="lower left")
    save(fig, "fig6_cassava")


# ------------------------------------------------------------------ Fig 7 sensitivity
def fig_sensitivity(sens):
    if not sens:
        print("sensitivity.json missing — skipped fig7")
        return
    labels = [s["variant"] for s in sens][::-1]
    yy = np.arange(len(labels))
    fig, axs = plt.subplots(1, 3, figsize=(190 * MM, 120 * MM), sharey=True)
    specs = [("mae5", "(a) Mean abs. difference (pp)", [], (0, 2.0)),
             ("cold_room", "(b) Cold room LCOE change (%)", [(-25.0, "RMI −25", ORANGE, "left"), (-20.1, "Max. if free −20.1", MUTED, "left")], (-27, -12)),
             ("chito", "(c) Chito LCOE change (%)", [(-20.5, "RMI −20.5 (band shaded)", ORANGE, "left")], (-24, -15))]
    for ax, (key, title, refs, xl) in zip(axs, specs):
        v = [s[key] for s in sens][::-1]
        base = sens[0][key]
        ax.hlines(yy, base, v, color=BLUE, lw=1.2, alpha=0.6)
        ax.scatter(v, yy, s=16, color=BLUE, zorder=3)
        ax.axvline(base, color=BLUE, lw=0.8, ls=":")
        for xv, lab, col, ha in refs:
            ax.axvline(xv, color=col, lw=1.0, ls="--")
            ax.text(xv + (0.03 if ha == "left" else -0.03) * (xl[1] - xl[0]), -1.1, lab, ha=ha, va="center",
                    fontsize=6.5, color=INK2)
        ax.set_ylim(-1.7, len(labels) - 0.4)
        if key == "chito":
            ax.axvspan(-22.5, -18.4, color=ORANGE, alpha=0.10, lw=0)
        ax.set_xlim(xl)
        ax.set_title(title, loc="left")
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(yy, labels, fontsize=6.8)
    save(fig, "fig7_sensitivity")


# ------------------------------------------------------------------ graphical abstract
def graphical_abstract(main, ext):
    fig = plt.figure(figsize=(1328 / 200, 531 / 200), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)

    def card(x, w, title, lines, color):
        ax.add_patch(FancyBboxPatch((x, 4), w, 32, boxstyle="round,pad=0.4,rounding_size=1.5", fc=color + "1a", ec=color, lw=1.2))
        ax.text(x + w / 2, 33.5, title, ha="center", va="top", fontsize=9.5, weight="bold", color=INK)
        ax.text(x + w / 2, 27, lines, ha="center", va="top", fontsize=7.6, color=INK2, linespacing=1.5)
    card(1.5, 24, "Published inputs only", "RMI (2024) report\ncharts → hourly loads\nappendix → costs\nsensitivities → LCOE method", ORANGE)
    card(28.5, 24, "Open hourly model", "dispatch + reserve\nabsorbs curtailed PV\nleast-cost augmentation\nno tuning to test cases", BLUE)
    for x in (26.2, 53.2):
        ax.annotate("", xy=(x + 2, 20), xytext=(x, 20), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.4))
    sub = fig.add_axes([0.615, 0.2, 0.165, 0.56])
    cases = main["cases"]
    y = [c["rmi_d_pct"] for c in cases]
    m = [c["d_pct_grow"] for c in cases]
    ch = ext["chito"]["prediction"]["grows"]["d_pct"]
    sub.plot([-28, 2], [-28, 2], color=MUTED, lw=0.8, ls="--")
    sub.scatter(y[:-1], m[:-1], s=18, color=BLUE, zorder=3)
    sub.scatter([-20.5], [ch], s=18, marker="D", color=BLUE, zorder=3)
    sub.scatter([y[-1]], [m[-1]], s=22, marker="X", color=ORANGE, zorder=3)
    sub.set_xlim(-28, 2)
    sub.set_ylim(-28, 2)
    sub.set_xlabel("RMI ΔLCOE (%)", fontsize=6.5)
    sub.set_ylabel("Model ΔLCOE (%)", fontsize=6.5)
    sub.tick_params(labelsize=6)
    sub.set_title("Model vs RMI", fontsize=7, loc="left")
    sub.annotate("RMI cold room", (y[-1], m[-1]), xytext=(-6, 7), textcoords="offset points", fontsize=6, color=INK2)
    card(79, 19.5, "Findings", "Energy share explains\n5 of 6 results\nHourly model needed\nfor evening loads, Chito\nCold room −25%:\nunexplained\nCassava: −4 to −7%", AQUA)
    fig.savefig(OUT / "graphical_abstract.png", dpi=200)
    fig.savefig(OUT / "graphical_abstract.pdf")
    plt.close(fig)
    print("saved graphical_abstract")


def fig_energy_share():
    bm = json.load(open(R / "benchmarks.json"))
    series = [("midday_10_15", "Midday 10–15", BLUE, "o"), ("flat_24h", "All day", AQUA, "s"),
              ("afternoon_15_19", "Late afternoon 15–19", YELLOW, "^"), ("evening_18_22", "Evening 18–22", ORANGE, "D")]
    fig, ax = plt.subplots(figsize=(120 * MM, 72 * MM))
    for key, label, colour, marker in series:
        rows = [r for r in bm["sweep"] if r["window"] == key]
        x, y = [100 * r["ratio"] for r in rows], [r["gap"] for r in rows]
        ax.plot(x, y, color=colour, marker=marker, ms=4.5, mec="white", mew=0.7, label=label)
        ax.annotate(label, (x[-1], y[-1]), xytext=(5, 0), textcoords="offset points", va="center", fontsize=7, color=INK2)
    ax.axhline(1, color=MUTED, lw=0.9, ls="--")
    ax.text(92, 1.2, "1 pp", fontsize=7, color=INK2)
    ax.set_xlim(0, 104)
    ax.set_ylim(0, 13)
    ax.set_xlabel("PUE load (% of community energy)")
    ax.set_ylabel("Rule minus hourly model (pp)")
    ax.legend(loc="upper left", fontsize=7)
    save(fig, "fig8_energy_share")


if __name__ == "__main__":
    main_r, ext_r, cas_r, sens_r = load()
    fig_method()
    fig_mechanism()
    fig_profiles()
    fig_validation(main_r, ext_r)
    fig_attainability(main_r)
    fig_cassava(cas_r)
    fig_sensitivity(sens_r)
    fig_energy_share()
    graphical_abstract(main_r, ext_r)
