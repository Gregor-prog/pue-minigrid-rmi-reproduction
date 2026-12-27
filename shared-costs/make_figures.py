from core import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a8a8a", "axes.labelcolor": "#191919", "xtick.color": "#444", "ytick.color": "#444", "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": .7, "axes.axisbelow": True, "savefig.bbox": "tight", "pdf.fonttype": 42})
BL, OR, AQ, GR = "#257de0", "#f47230", "#00b894", "#666666"; R = lambda n: json.load(open(f"{OUT}/{n}.json")); DR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
def save(f, n): f.savefig(f"{DR}/{n}.pdf"); f.savefig(f"{DR}/{n}.png", dpi=600); plt.close(f)
t1 = {r["load"]: r for r in R("t1")}; t8 = R("t8_summary"); t7 = R("t7_disc"); t34 = R("t34"); g = t34["g"]
# Fig 1
rows = [("Rice mill, 6.2 kWh/day", t1["rice_mill"], t8["rice_mill"]), ("Cassava grating hub, 17.5 kWh/day", t1["grating hub 5 t/day"], t8["grating hub"]), ("Oil palm mini-factory, 20 kWh/day", t1["oil_palm"], t8["oil_palm"]), ("Cold room, 34 kWh/day", t1["cold_room"], t8["cold_room"]), ("29 machines at Chito, 112 kWh/day", t7, None)]
f, a = plt.subplots(figsize=(6.6, 2.9)); a.grid(axis="y", visible=False)
for i, (n, r, v) in enumerate(rows):
    y = len(rows) - 1 - i; d = r.get("disc", r); a.plot([r["free"]] * 2, [y - .3, y + .3], c=GR, lw=2, label="Limit: load served at no cost" if i == 0 else None)
    for k, c, o, l, mk in (("spare", BL, .13, "Uses spare capacity", "o"), ("none", OR, -.13, "No spare capacity", "s")):
        if v: a.plot([v[k][0], v[k][2]], [y + o] * 2, c=c, lw=2.5, alpha=.35, solid_capstyle="round")
        a.plot(v[k][1] if v else d[k], y + o, mk, c=c, ms=6.5, mec="white", mew=.8, label=l if i == 0 else None)
a.set_yticks(range(len(rows))[::-1], [r[0] for r in rows]); a.set(xlabel="Change in cost per kWh, %", xlim=(-25, 0)); a.tick_params(axis="y", length=0); a.legend(frameon=False, fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(.32, 1.0), columnspacing=1.2, handletextpad=.4); save(f, "Figure_1")
# Fig 2
f, ax = plt.subplots(1, 4, figsize=(7.4, 2.5), sharey=True)
for a, (w, t) in zip(ax, (("midday", "Midday, 10:00–15:00"), ("late afternoon", "Afternoon, 15:00–19:00"), ("evening", "Evening, 18:00–22:00"), ("all day", "All day"))):
    r = R("t2_" + w.replace(" ", "_")); x = [100 * q["kwh"] / 135 for q in r]
    a.plot(x, [q["free"] for q in r], c=GR, lw=1.5, ls="--", label="Limit: load served at no cost"); a.plot(x, [q["disc"]["spare"] for q in r], "o-", c=BL, lw=2, ms=4, label="Uses spare capacity"); a.plot(x, [q["disc"]["none"] for q in r], "s-", c=OR, lw=2, ms=4, label="No spare capacity")
    a.set_title(t, fontsize=8.5, loc="left"); a.set(xlim=(0, 104), ylim=(-52, 0), xticks=(0, 50, 100))
ax[0].set_ylabel("Change in cost per kWh, %"); f.supxlabel("Added energy, % of community energy", fontsize=9, y=-.04); ax[0].legend(*ax[0].get_legend_handles_labels(), frameon=False, fontsize=8, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.1)); f.subplots_adjust(wspace=.12); save(f, "Figure_2")
# Fig 3
f, ax = plt.subplots(1, 2, figsize=(7.4, 3.0), gridspec_kw=dict(width_ratios=(1, 1.1))); a = ax[0]; S = M.OM_LIFETIME / M.OM_BASE; bot = np.zeros(3); xs = np.arange(3); E = [M.lifetime_kwh(r["n"] * .27, 0) for r in t34["t4"]]
parts = [("Generation", [r["gen"] for r in t34["t4"]], BL), ("Lines, connections, project costs", [r["other_cap_kwh"] + r["resid_kwh"] for r in t34["t4"]], AQ), ("Operation: part per connection", [t34["ko"] * r["n"] * S / e for r, e in zip(t34["t4"], E)], "#f2a600"), ("Operation: fixed part", [t34["o0"] * S / e for e in E], OR)]
for n, v, c in parts: a.bar(xs, v, .56, bottom=bot, color=c, edgecolor="white", lw=1.5, label=n); bot += np.array(v)
for x, b, r in zip(xs, bot, t34["t4"]): a.text(x, b + .015, f"{b:.2f}", ha="center", fontsize=8.5, color="#191919")
a.set_xticks(xs, ["200", "500", "1,000"]); a.set(xlabel="Connections", ylabel="Cost, US$/kWh", ylim=(0, 1.42), yticks=(0, .2, .4, .6, .8, 1)); a.grid(axis="x", visible=False); h, l = a.get_legend_handles_labels(); a.legend(h[::-1], l[::-1], frameon=False, fontsize=7.6, loc="upper left", bbox_to_anchor=(-.02, 1.03), labelspacing=.3); a.set_title("a  Published system sizes", loc="left", fontsize=9)
a = ax[1]; s = np.linspace(0, 1, 101); q = lambda m, fo: 100 * s / (1 + s) * (g * m + (1 - g) * fo - 1)
for y, c, t, st in ((q(1, 1), GR, "everything grows in step", ":"), (q(1, t34["f_households"]), AQ, "more households", "-"), (q(1, 0), OR, "machines, no spare capacity", "-")): a.plot(100 * s, y, c=c, lw=2, ls=st); a.text(38, np.interp(38, 100 * s, y) + 2.6, t, fontsize=8, color="#191919", ha="left")
a.set(xlabel="Added energy, % of community energy", ylabel="Change in cost per kWh, %", xlim=(0, 100), ylim=(-46, 5)); a.set_title("b  Two ways to grow a 500-connection system", loc="left", fontsize=9); f.tight_layout(w_pad=2); save(f, "Figure_3")
# Fig 4
t9 = R("t9"); f, a = plt.subplots(figsize=(5.4, 3.7)); a.grid(False); G, F = np.meshgrid(np.linspace(0, 1, 201), np.linspace(0, 1.4, 281)); Z = -100 * .3 / 1.3 * (1 - G) * (1 - F); cm = LinearSegmentedColormap.from_list("b", ["#1757ac", "#6aabf1", "#cce3fd", "#f3f3f3", "#fbd3bd"])
im = a.contourf(G, F, Z, levels=np.arange(-24, 10, 2), cmap=cm, vmin=-24, vmax=8); cs_ = a.contour(G, F, Z, levels=[-20, -15, -10, -5, 0], colors="#444", linewidths=[.7] * 4 + [1.6], linestyles="-"); a.clabel(cs_, fmt=lambda v: f"{v:.0f}%", fontsize=7.5, manual=[(.06, .05), (.2, .17), (.3, .4), (.3, .7), (.3, 1.0)])
for x, y, t, dx, dy, ha in ((g, 0, "RMI, machines", 9, 7, "left"), (g, t34["f_households"], "RMI, more households", 9, -4, "left"), (t9["Zambia2"]["g"], t9["Zambia2"]["f"], "Farthing et al., Zambia", 9, -3, "left"), (t9["Kenya2"]["g"], t9["Kenya2"]["f"], "Farthing et al., Kenya", 9, -3, "left"), (t9["Zambia2"]["g"], t9["Zambia2"]["f_fixed"], "with set-up and\nlabour held fixed", 16, 6, "left")):
    a.plot(x, y, "o", c="#191919", ms=6, mec="white", mew=1, clip_on=False, zorder=5); a.annotate(t, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=8, ha=ha, zorder=6)
a.plot(t9["Kenya2"]["g"], t9["Kenya2"]["f_fixed"], "o", c="#191919", ms=6, mec="white", mew=1, zorder=5); a.set(xlabel="Generation's share of lifetime cost, g", ylabel="Growth of the other costs, f\n(0 = none, 1 = in step with energy)", xlim=(0, 1), ylim=(0, 1.4)); cb = f.colorbar(im, ax=a, ticks=[-20, -15, -10, -5, 0, 5], pad=.03); cb.set_label("Change in cost per kWh, %", fontsize=8.5); cb.outline.set_visible(False); save(f, "Figure_4")
