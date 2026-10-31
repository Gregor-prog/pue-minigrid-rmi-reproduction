"""Open surplus-absorption model for productive-use (PUE) load impact on minigrid LCOE.

Method (see paper Section 3):
  1. Hourly (8760 h) load-following dispatch of the fixed, published RMI baseline
     system (52.9 kWp PV / 112 kWh battery / 16 kW diesel).
  2. The PUE load is added to the baseline load. Any part of it that can be served
     from PV that the baseline system was curtailing is absorbed endogenously.
  3. A bounded least-cost local augmentation search (PV, battery, diesel can only be
     added, never removed) restores the baseline reliability level.
  4. Relative LCOE change = LCOE(augmented, base+PUE) / LCOE(baseline) - 1.

Every numeric input marked ASSUMPTION must be replaced by a cited value before the
results are reported in the paper. Run:  python pue_model.py --help
"""
from __future__ import annotations

import argparse
import json
import math
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np

HOURS = 8760
HERE = Path(__file__).resolve().parent


# --------------------------------------------------------------------------- inputs
@dataclass
class DispatchParams:
    soc_min: float = 0.20          # ASSUMPTION: Li-ion minimum state of charge
    eta_rt: float = 0.90           # ASSUMPTION: battery round-trip efficiency
    c_rate: float = 0.5            # ASSUMPTION: max charge/discharge power per kWh
    dg_min_load: float = 0.25      # ASSUMPTION: diesel minimum load ratio
    fuel_a: float = 0.08           # ASSUMPTION: L/h per kW rated (no-load intercept)
    fuel_b: float = 0.25           # ASSUMPTION: L/kWh output (fuel curve slope)
    reserve_load: float = 0.0      # operating reserve as share of load (HOMER default 0.10)
    reserve_pv: float = 0.0        # operating reserve as share of PV output (HOMER default 0.25)


@dataclass
class Costs:
    # Baseline totals published by RMI (2024) for the 500-connection reference site.
    baseline_capex: float = 221_527.0
    baseline_om: float = 11_275.0
    # Generation unit costs: ASSUMPTION placeholders - replace with benchmark values
    # (e.g. ESMAP/RMI minigrid cost benchmarking, NREL ATB) and cite them.
    pv_per_kwp: float = 900.0
    batt_per_kwh: float = 450.0
    diesel_per_kw: float = 550.0
    gen_om_frac: float = 0.02      # ASSUMPTION: annual O&M as fraction of generation capex
    dg_om_per_hour: float = 0.40   # ASSUMPTION: $/operating hour
    fuel_price: float = 1.00       # ASSUMPTION: $/L delivered diesel
    batt_cal_life: float = 8.0     # years (as in the original manuscript)
    batt_cycle_life: float = 3000  # ASSUMPTION: equivalent full cycles at rated depth of discharge
    dg_life_hours: float = 15_000  # ASSUMPTION
    years: int = 20
    rate: float = 0.10

    def crf(self) -> float:
        r, n = self.rate, self.years
        return r * (1 + r) ** n / ((1 + r) ** n - 1)


BASELINE = dict(pv_kwp=52.9, batt_kwh=112.0, diesel_kw=16.0)

# RMI (2024) reported relative LCOE change per PUE case, and the original
# incremental model (v1) predictions from Table 1 of the first manuscript draft.
RMI_CASES = {
    #  name              kWh/day  RMI dLCOE   v1 dLCOE  timing
    "wet_grinder":      (0.9,     0.0,        -0.5,     "day"),
    "e_two_wheeler":    (1.3,     0.0,        -0.7,     "day"),
    "hammer_mill":      (2.0,     0.0,        -1.0,     "day_pm"),
    "rice_mill":        (6.2,    -3.6,        -3.1,     "day_pm"),
    "oil_palm":         (20.0,  -12.5,        -9.0,     "day"),
    "cold_room":        (34.0,  -25.0,        -5.6,     "continuous"),
}


# ------------------------------------------------------------------- profiles
def fetch_pvgis(lat: float, lon: float, year: int = 2019, loss: float = 14.0) -> np.ndarray:
    """Hourly AC output (kW per kWp) for one year from the EU JRC PVGIS API."""
    url = ("https://re.jrc.ec.europa.eu/api/v5_2/seriescalc?"
           f"lat={lat}&lon={lon}&pvcalculation=1&peakpower=1&loss={loss}"
           f"&optimalangles=1&startyear={year}&endyear={year}&outputformat=json")
    with urllib.request.urlopen(url, timeout=60) as r:
        data = json.load(r)
    p = np.array([h["P"] for h in data["outputs"]["hourly"]], dtype=float) / 1000.0
    return p[:HOURS]  # leap years: trims 31 Dec; prefer non-leap years


def pv_profile(lat: float, lon: float, year: int) -> np.ndarray:
    cache = HERE / "data" / f"pvgis_{lat}_{lon}_{year}.npy"
    if cache.exists():
        return np.load(cache)
    p = fetch_pvgis(lat, lon, year)
    cache.parent.mkdir(exist_ok=True)
    np.save(cache, p)
    return p


def daily_shape(hours_weights: dict[range | int, float]) -> np.ndarray:
    s = np.zeros(24)
    for k, w in hours_weights.items():
        idx = list(k) if isinstance(k, range) else [k]
        s[idx] = w
    return s / s.sum()


# ASSUMPTION: placeholder shapes. Replace with profiles digitised from RMI (2024)
# (baseline residential profile and per-equipment PUE profiles) before publication.
BASE_SHAPE = daily_shape({range(0, 6): 0.4, range(6, 9): 0.6, range(9, 17): 0.5,
                          17: 0.9, range(18, 22): 1.7, range(22, 24): 0.8})
PUE_SHAPES = {
    "day": daily_shape({range(8, 17): 1.0}),
    "day_pm": daily_shape({range(8, 13): 0.6, range(13, 18): 1.0}),
    "continuous": None,  # built from ambient temperature proxy below
}


def continuous_shape() -> np.ndarray:
    h = np.arange(24)
    s = 1.0 + 0.25 * np.cos(2 * np.pi * (h - 14) / 24)  # compressor duty peaks mid-afternoon
    return s / s.sum()


def annual(shape: np.ndarray, kwh_day: float, noise: float = 0.0, seed: int = 0) -> np.ndarray:
    days = HOURS // 24
    f = np.ones(days)
    if noise:
        f = np.clip(np.random.default_rng(seed).normal(1, noise, days), 0.5, 1.5)
    return (np.outer(f, shape) * kwh_day).ravel()


def pue_load(timing: str, kwh_day: float) -> np.ndarray:
    shape = continuous_shape() if timing == "continuous" else PUE_SHAPES[timing]
    return annual(shape, kwh_day)


def deferrable_cold_room(kwh_day: float, curtail: np.ndarray, must_run: float = 0.5,
                         p_max_factor: float = 2.5) -> np.ndarray:
    """Cold room with thermal mass: `must_run` share of energy is spread over 24 h,
    the rest is scheduled day by day into the hours with most baseline PV curtailment
    (pre-cooling), capped at p_max_factor x average compressor power."""
    base = annual(continuous_shape(), kwh_day * must_run)
    flex_day = kwh_day * (1 - must_run)
    cap = p_max_factor * kwh_day / 24
    out = base.copy()
    for d in range(HOURS // 24):
        sl = slice(24 * d, 24 * d + 24)
        room = np.maximum(cap - out[sl], 0)
        remaining = flex_day
        for h in np.argsort(-curtail[sl]):          # most surplus first
            take = min(room[h], remaining, max(curtail[sl][h], 0))
            out[sl][h] += take
            remaining -= take
        if remaining > 1e-9:                         # not enough surplus: spread evenly
            out[sl] += remaining / 24
    return out


# -------------------------------------------------------------------- dispatch
def dispatch(pv1: np.ndarray, load: np.ndarray, pv_kwp, batt_kwh, diesel_kw,
             p: DispatchParams, keep_curtail: bool = False) -> dict:
    """Load-following dispatch, vectorised over N candidate systems."""
    pv_kwp, batt_kwh, diesel_kw = (np.atleast_1d(np.asarray(x, float))
                                   for x in (pv_kwp, batt_kwh, diesel_kw))
    n = max(len(pv_kwp), len(batt_kwh), len(diesel_kw))
    pv_kwp, batt_kwh, diesel_kw = (np.broadcast_to(x, (n,)) for x in (pv_kwp, batt_kwh, diesel_kw))
    se = math.sqrt(p.eta_rt)
    e_min, e_max, p_b = p.soc_min * batt_kwh, batt_kwh.copy(), p.c_rate * batt_kwh
    e = e_max.copy()
    acc = {k: np.zeros(n) for k in ("unmet", "curtailed", "fuel", "throughput", "dg_hours", "dg_kwh",
                                    "reserve_short")}
    curtail_h = np.zeros((HOURS, n)) if keep_curtail else None
    has_dg = diesel_kw > 0
    for h in range(HOURS):
        pv_out = pv_kwp * pv1[h]
        # operating reserve (HOMER-style): PV + available battery power must cover load plus a
        # margin, otherwise the genset is started; any remaining gap is a capacity shortage
        batt_avail = np.maximum(np.minimum(p_b, (e - e_min) * se), 0)
        required = load[h] * (1 + p.reserve_load) + p.reserve_pv * pv_out
        need_dg = required > pv_out + batt_avail + 1e-9
        acc["reserve_short"] += np.maximum(required - pv_out - batt_avail - np.where(has_dg, diesel_kw, 0), 0)
        net = pv_out - load[h]
        surplus, deficit = np.maximum(net, 0), np.maximum(-net, 0)
        ch = np.minimum(np.minimum(surplus, p_b), (e_max - e) / se)
        e += ch * se
        cur = surplus - ch
        dis = np.maximum(np.minimum(np.minimum(deficit, p_b), (e - e_min) * se), 0)
        e -= dis / se
        acc["throughput"] += dis
        rem = deficit - dis
        run = ((rem > 1e-9) | need_dg) & has_dg
        out = np.where(run, np.minimum(rem, diesel_kw), 0.0)
        gen = np.where(run, np.maximum(out, p.dg_min_load * diesel_kw), 0.0)
        extra = gen - out                      # genset output above load: charge battery if idle, else dump
        ch2 = np.where(dis > 0, 0.0, np.minimum(np.minimum(extra, p_b - ch), (e_max - e) / se))
        e += ch2 * se
        cur = cur + extra - ch2
        acc["curtailed"] += cur
        if keep_curtail:
            curtail_h[h] = cur
        acc["fuel"] += np.where(run, p.fuel_a * diesel_kw + p.fuel_b * gen, 0.0)
        acc["dg_hours"] += run
        acc["dg_kwh"] += gen
        acc["unmet"] += rem - out
    acc["load"] = float(load.sum())
    acc["served"] = acc["load"] - acc["unmet"]
    acc["curtail_h"] = curtail_h
    return acc


def lcoe(res: dict, pv_kwp, batt_kwh, diesel_kw, c: Costs, p: DispatchParams) -> tuple[np.ndarray, np.ndarray]:
    """Returns (NPC, LCOE). Generation costs scale with capacity; the remainder of the
    published baseline capex/O&M (distribution network, connections, soft costs) is a
    fixed cost that does not scale with PUE load."""
    pv_kwp, batt_kwh, diesel_kw = (np.atleast_1d(np.asarray(x, float)) for x in (pv_kwp, batt_kwh, diesel_kw))
    gen_base = (BASELINE["pv_kwp"] * c.pv_per_kwp + BASELINE["batt_kwh"] * c.batt_per_kwh
                + BASELINE["diesel_kw"] * c.diesel_per_kw)
    fixed_capex = c.baseline_capex - gen_base
    if fixed_capex < 0:
        raise ValueError("Generation unit costs exceed the published baseline capex.")
    fixed_om = max(c.baseline_om - c.gen_om_frac * gen_base, 0.0)

    gen_capex = pv_kwp * c.pv_per_kwp + batt_kwh * c.batt_per_kwh + diesel_kw * c.diesel_per_kw
    capex = fixed_capex + gen_capex
    annual_cost = (fixed_om + c.gen_om_frac * gen_capex + res["fuel"] * c.fuel_price
                   + res["dg_hours"] * c.dg_om_per_hour)

    def replacements(unit_cost, life):
        total = np.zeros(np.broadcast(unit_cost, life).shape)
        for k in range(1, c.years + 1):
            t = k * life
            total += np.where(t < c.years, unit_cost / (1 + c.rate) ** t, 0.0)
        return total

    usable = batt_kwh * (1 - p.soc_min)
    batt_life = np.minimum(c.batt_cal_life, c.batt_cycle_life * usable / np.maximum(res["throughput"], 1e-9))
    batt_life = np.maximum(batt_life, 1.0)
    dg_life = np.where(res["dg_hours"] > 0, c.dg_life_hours / np.maximum(res["dg_hours"], 1e-9), 1e9)
    dg_life = np.clip(dg_life, 1.0, c.years + 1.0)
    npc = (capex + annual_cost / c.crf()
           + replacements(batt_kwh * c.batt_per_kwh, batt_life)
           + replacements(diesel_kw * c.diesel_per_kw, dg_life))
    return npc, npc * c.crf() / res["served"]


# ------------------------------------------------------------- augmentation
def augment(pv1, total_load, pue_kwh_day, target_unmet_frac, c, p, steps=(13, 13, 5)):
    """Least-cost bounded local augmentation of the baseline system."""
    psh = pv1.sum() / 365
    pv_max = max(3.0 * pue_kwh_day / psh, 1.0)
    b_max = max(3.0 * pue_kwh_day, 2.0)
    d_max = max(2.0 * pue_kwh_day / 8, 2.0)
    g = np.meshgrid(np.linspace(0, pv_max, steps[0]), np.linspace(0, b_max, steps[1]),
                    np.linspace(0, d_max, steps[2]), indexing="ij")
    dpv, db, dd = (x.ravel() for x in g)
    pv, b, d = BASELINE["pv_kwp"] + dpv, BASELINE["batt_kwh"] + db, BASELINE["diesel_kw"] + dd
    res = dispatch(pv1, total_load, pv, b, d, p)
    npc, lc = lcoe(res, pv, b, d, c, p)
    feasible = res["unmet"] / res["load"] <= target_unmet_frac + 1e-4
    if not feasible.any():
        i = int(np.argmin(res["unmet"]))
    else:
        i = int(np.argmin(np.where(feasible, npc, np.inf)))
    return dict(lcoe=float(lc[i]), npc=float(npc[i]), d_pv=float(dpv[i]), d_batt=float(db[i]),
                d_diesel=float(dd[i]), unmet_frac=float(res["unmet"][i] / res["load"]),
                feasible=bool(feasible.any()))


def run_case(pv1, base_kwh_day, pue, c, p, unmet_tol=0.01):
    """Relative LCOE change (%) for adding a PUE load (array or (timing, kWh/day))."""
    base_load = annual(BASE_SHAPE, base_kwh_day, noise=0.10, seed=1)
    b = dispatch(pv1, base_load, **BASELINE, p=p, keep_curtail=True)
    _, base_lcoe = lcoe(b, **BASELINE, c=c, p=p)
    base_unmet = float(b["unmet"][0] / b["load"])
    target = max(base_unmet, unmet_tol)
    if isinstance(pue, tuple) and pue[0] == "deferrable":
        pue_arr = deferrable_cold_room(pue[1], b["curtail_h"][:, 0])
    elif isinstance(pue, tuple):
        pue_arr = pue_load(*pue)
    else:
        pue_arr = pue
    a = augment(pv1, base_load + pue_arr, pue_arr.sum() / 365, target, c, p)
    return dict(d_lcoe_pct=100 * (a["lcoe"] / float(base_lcoe[0]) - 1), base_lcoe=float(base_lcoe[0]),
                base_unmet=base_unmet, base_curtail_kwh_day=float(b["curtailed"][0] / 365), **a)


# ----------------------------------------------------------------- validation
def mae(e):
    return float(np.mean(np.abs(e)))


def loo_validation(pv1, c, p, base_grid):
    names = list(RMI_CASES)
    x = np.array([RMI_CASES[k][0] for k in names])
    y = np.array([RMI_CASES[k][1] for k in names])
    v1 = np.array([RMI_CASES[k][2] for k in names])
    pred = np.zeros((len(base_grid), len(names)))
    for gi, eb in enumerate(base_grid):
        for j, k in enumerate(names):
            kwh, _, _, timing = RMI_CASES[k]
            pred[gi, j] = run_case(pv1, eb, (timing, kwh), c, p)["d_lcoe_pct"]
    loo_model, loo_lin, chosen = np.zeros(len(names)), np.zeros(len(names)), []
    for j in range(len(names)):
        tr = np.arange(len(names)) != j
        gi = int(np.argmin(np.abs(pred[:, tr] - y[tr]).mean(axis=1)))
        chosen.append(base_grid[gi])
        loo_model[j] = pred[gi, j]
        slope = (x[tr] @ y[tr]) / (x[tr] @ x[tr])  # linear-through-origin baseline
        loo_lin[j] = slope * x[j]
    day = np.array([RMI_CASES[k][3] != "continuous" for k in names])
    summary = {}
    for label, pr in (("zero_change", np.zeros_like(y)), ("proportional_rule_loo", loo_lin),
                      ("static_incremental", v1), ("this_model_loo", loo_model)):
        err = pr - y
        summary[label] = dict(mae_all=mae(err), mae_daytime=mae(err[day]),
                              bias_all=float(err.mean()), max_abs=float(np.abs(err).max()))
    return dict(cases=names, rmi=y.tolist(), v1=v1.tolist(), loo_model=loo_model.tolist(),
                loo_linear=loo_lin.tolist(), chosen_base_kwh_day=chosen,
                grid=base_grid, grid_predictions=pred.tolist(), summary=summary)


def cassava_scenarios(pv1, base_kwh_day, c, p, motor_kw=(3.7, 5.5), tonnes_day=(0.6, 2.0),
                      throughput_t_h=0.3, load_factor=0.7):
    """Electric grater scenarios. ASSUMPTION: motor ratings, load factor and cooperative
    throughput must be replaced with cited values."""
    out = []
    windows = {"morning_7_9": range(7, 10), "midday_11_14": range(11, 15)}
    for m in motor_kw:
        for t in tonnes_day:
            hours = t / throughput_t_h
            kwh = m * load_factor * hours
            for wname, w in windows.items():
                r = run_case(pv1, base_kwh_day, annual(daily_shape({w: 1.0}), kwh), c, p)
                out.append(dict(motor_kw=m, tonnes_day=t, kwh_day=round(kwh, 2), window=wname,
                                d_lcoe_pct=r["d_lcoe_pct"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lat", type=float, default=7.38)   # Ibadan
    ap.add_argument("--lon", type=float, default=3.94)
    ap.add_argument("--year", type=int, default=2019)
    ap.add_argument("--base-grid", type=float, nargs="+", default=[60, 80, 100, 130, 160, 200],
                    help="candidate baseline demand (kWh/day) for leave-one-out calibration")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()

    c, p = Costs(), DispatchParams()
    pv1 = pv_profile(args.lat, args.lon, args.year)
    args.out.mkdir(exist_ok=True)
    print(f"PV yield: {pv1.sum() / 365:.2f} kWh/kWp/day")

    v = loo_validation(pv1, c, p, args.base_grid)
    eb = float(np.median(v["chosen_base_kwh_day"]))
    cold_def = run_case(pv1, eb, ("deferrable", 34.0), c, p)
    cold_fix = run_case(pv1, eb, ("continuous", 34.0), c, p)
    cas = cassava_scenarios(pv1, eb, c, p)
    results = dict(inputs=dict(costs=asdict(c), dispatch=asdict(p), lat=args.lat, lon=args.lon,
                               year=args.year), validation=v, calibrated_base_kwh_day=eb,
                   cold_room_fixed=cold_fix, cold_room_deferrable=cold_def, cassava=cas)
    (args.out / "results.json").write_text(json.dumps(results, indent=2))

    print("\nLeave-one-out validation (relative LCOE change, %)")
    print(f"{'case':16s}{'RMI':>8s}{'v1':>8s}{'linear':>8s}{'model':>8s}")
    for i, k in enumerate(v["cases"]):
        print(f"{k:16s}{v['rmi'][i]:8.1f}{v['v1'][i]:8.1f}{v['loo_linear'][i]:8.1f}{v['loo_model'][i]:8.1f}")
    print("\nSkill summary (pp)")
    for k, s in v["summary"].items():
        print(f"  {k:16s} MAE all {s['mae_all']:5.2f} | MAE daytime {s['mae_daytime']:5.2f} | bias {s['bias_all']:+5.2f}")
    print(f"\nCold room @ {eb:.0f} kWh/day base: fixed profile {cold_fix['d_lcoe_pct']:.1f}%, "
          f"deferrable {cold_def['d_lcoe_pct']:.1f}%  (RMI -25.0%)")
    print("Cassava grater scenarios:")
    for r in cas:
        print(f"  {r['motor_kw']} kW, {r['tonnes_day']} t/d, {r['kwh_day']} kWh/d, {r['window']}: {r['d_lcoe_pct']:.1f}%")


if __name__ == "__main__":
    main()
