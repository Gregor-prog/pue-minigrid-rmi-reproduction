"""Benchmarks and new tests for the attainability analysis.

A. Compares the hourly model with two benchmarks that use no dispatch at all:
   no change, and the energy-share rule (Eq. 4: E_base / (E_base + E_PUE) - 1).
B. Maps where the energy-share rule breaks down, by load size and operating window.
C. Asks what would have to differ for RMI's cold-room figure to hold.
D. Runs the surveyed cassava grater as a seasonal load.

Run:  python benchmarks.py      -> results/benchmarks.json
"""
from __future__ import annotations

import json

import numpy as np

import pue_model_rmi as M
from pue_model import dispatch, pv_profile
from sensitivity import base_cost
from validate_extended import CHITO_LOC

SIZES = (5, 10, 20, 40, 80, 135)
WINDOWS = {"midday_10_15": range(10, 15), "afternoon_15_19": range(15, 19),
           "evening_18_22": range(18, 22), "flat_24h": range(0, 24)}
GRATER_KWH_T = 3.5   # surveyed 5 kW, 1,000 kg/h grater at 0.7 loading
SURVEYED_T_YEAR = 2.14 * 365  # 782 t/yr surveyed, as in Table 7


def share_rule(kwh, grows=True):
    return 100 * (M.lifetime_kwh(M.BASE_KWH_DAY, 0) / M.lifetime_kwh(M.BASE_KWH_DAY, kwh, grows) - 1)


def pct(rec, lcoe0, d_cost, e):
    return 100 * ((rec["non_om_lifetime_cost"] + d_cost + M.OM_LIFETIME) / e / lcoe0 - 1)


def surplus_share(pv1, base_load, pue_load):
    """Share of PUE energy served from PV the reference system would otherwise curtail."""
    s = M.BASE_SYS
    r0 = dispatch(pv1, base_load, s["pv_kwp"], s["batt_kwh"], s["diesel_kw"], M.DP)
    r1 = dispatch(pv1, base_load + pue_load, s["pv_kwp"], s["batt_kwh"], s["diesel_kw"], M.DP)
    return float((r0["curtailed"][0] - r1["curtailed"][0]) / pue_load.sum())


def main():
    rec = M.reconstruct_lcoe()
    pv1 = pv_profile(*M.ABUJA, 2019)
    community, pue = M.load_profiles()
    base_load = M.with_variability(community, seed=1)
    M.BASE_PEAK = base_load.max()
    base_non_om, base = base_cost(pv1, base_load, M.BASE_SYS)
    lcoe0 = (rec["non_om_lifetime_cost"] + M.OM_LIFETIME) / M.lifetime_kwh(M.BASE_KWH_DAY, 0)
    saved = json.load(open(M.HERE / "results" / "results_rmi_inputs.json"))["cases"]

    # A. Benchmarks on the six single-load cases
    rows = []
    for c in saved:
        p = M.with_variability(pue[c["case"]], seed=2)
        rows.append(dict(case=c["case"], kwh_day=c["kwh_day"], rmi=c["rmi_d_pct"], band=c["rmi_band"],
                         model_grow=c["d_pct_grow"], model_flat=c["d_pct_flat"],
                         rule_grow=share_rule(c["kwh_day"], True), rule_flat=share_rule(c["kwh_day"], False),
                         surplus_share=surplus_share(pv1, base_load, p)))

    def score(key):
        e = [abs(r[key] - r["rmi"]) for r in rows if r["case"] != "cold_room"]
        return dict(mae5=float(np.mean(e)), max5=float(np.max(e)),
                    in_band=sum(r["band"][0] <= r[key] <= r["band"][1] for r in rows))
    for r in rows:
        r["zero"] = 0.0
    bench = {k: score(k) for k in ("zero", "rule_grow", "rule_flat", "model_grow", "model_flat")}

    # Chito: same comparison from the digitised loads
    raw = json.load(open(M.SRC))["ex25_chito_kw"]
    comm = np.array(raw["right|(0.475, 0.794, 0.928)|75|ribbon"], float)
    both = np.array(raw["right|(0.0, 0.236, 0.402)|73|ribbon"], float)
    comm[0], both[0] = (comm[23] + comm[1]) / 2, (both[23] + both[1]) / 2
    ch_pue = np.clip(both - comm, 0, None)
    e0 = M.lifetime_kwh(comm.sum(), 0)
    chito = dict(rule_grow=100 * (e0 / M.lifetime_kwh(comm.sum(), ch_pue.sum(), True) - 1),
                 rule_flat=100 * (e0 / M.lifetime_kwh(comm.sum(), ch_pue.sum(), False) - 1),
                 rmi=100 * (0.35 / 0.44 - 1), band=[100 * (0.345 / 0.445 - 1), 100 * (0.355 / 0.435 - 1)])

    # B. Where the energy-share rule breaks down
    sweep = []
    for w, hrs in WINDOWS.items():
        for kwh in SIZES:
            shape = np.zeros(24)
            shape[list(hrs)] = kwh / len(hrs)
            p = M.with_variability(shape, seed=3)
            a = M.augment(pv1, base_load + p, kwh, dg_max=max(8.0, float(np.ceil(1.25 * kwh / len(hrs)))))
            d_cost = a["non_om"] - base_non_om
            model = pct(rec, lcoe0, d_cost, M.lifetime_kwh(M.BASE_KWH_DAY, kwh, True))
            sweep.append(dict(window=w, kwh_day=kwh, ratio=kwh / M.BASE_KWH_DAY, model=model, rule=share_rule(kwh),
                              gap=model - share_rule(kwh), d_cost=d_cost, surplus_share=surplus_share(pv1, base_load, p)))
            print(f"{w:16s}{kwh:5d} kWh/d  model {model:6.1f}  rule {share_rule(kwh):6.1f}  gap {model - share_rule(kwh):5.1f} pp"
                  f"  surplus {sweep[-1]['surplus_share']:.0%}  dC {d_cost:8.0f}", flush=True)

    # C. What the cold-room figure would need
    e_grow = M.lifetime_kwh(M.BASE_KWH_DAY, 34, True)
    e_flat = M.lifetime_kwh(M.BASE_KWH_DAY, 34, False)
    total = rec["non_om_lifetime_cost"] + M.OM_LIFETIME
    fuel_life = float(base["fuel"]) * M.DIESEL_PRICE * M.YEARS
    def need(lcoe, e):
        return lcoe * e - total
    daily = lambda target, grows, d_cost: next(
        k for k in np.arange(34, 400, 0.1)
        if (total + d_cost) / M.lifetime_kwh(M.BASE_KWH_DAY, k, grows) <= target)
    cold = dict(
        lifetime_om=M.OM_LIFETIME, lifetime_fuel_base=fuel_life,
        needed_d_cost_grow=[need(0.415, e_grow), need(0.425, e_grow)],
        needed_d_cost_flat=[need(0.415, e_flat), need(0.425, e_flat)],
        om_cut_grow=[-need(0.425, e_grow) / M.OM_LIFETIME * 100, -need(0.415, e_grow) / M.OM_LIFETIME * 100],
        om_cut_flat=[-need(0.425, e_flat) / M.OM_LIFETIME * 100, -need(0.415, e_flat) / M.OM_LIFETIME * 100],
        om_cut_with_model_cost=[(17653 - need(0.425, e_grow)) / M.OM_LIFETIME * 100,
                                (17653 - need(0.415, e_grow)) / M.OM_LIFETIME * 100],
        kwh_day_needed_free=float(daily(0.42, True, 0)), kwh_day_needed_model_cost=float(daily(0.42, True, 17653)),
        kwh_day_needed_free_flat=float(daily(0.42, False, 0)),
        rmi_tariff_change=100 * (0.70 / 0.95 - 1), sales_increase_34=100 * 34 / M.BASE_KWH_DAY)

    # D. Seasonal cassava: same grater, midday operation
    seasonal = []
    for label, tonnes_year, months in (("year-round", SURVEYED_T_YEAR, 12), ("same tonnage, 8 months", SURVEYED_T_YEAR, 8),
                                       ("same tonnage, 6 months", SURVEYED_T_YEAR, 6),
                                       ("same daily rate, 8 months", SURVEYED_T_YEAR * 8 / 12, 8),
                                       ("same daily rate, 6 months", SURVEYED_T_YEAR * 6 / 12, 6),
                                       ("hub year-round", 5 * 365, 12), ("hub, same daily rate, 6 months", 5 * 365 / 2, 6)):
        days = int(round(365 * months / 12))
        kwh_active = GRATER_KWH_T * tonnes_year / days
        shape = np.zeros(24)
        shape[list(WINDOWS["midday_10_15"])] = kwh_active / 5
        p = M.with_variability(shape, seed=3).reshape(365, 24)
        p[days:] = 0
        kwh_mean = kwh_active * days / 365
        a = M.augment(pv1, base_load + p.ravel(), kwh_active)
        d_cost = a["non_om"] - base_non_om
        seasonal.append(dict(case=label, months=months, kwh_active=kwh_active, kwh_mean=kwh_mean, d_cost=d_cost,
                             grow=pct(rec, lcoe0, d_cost, M.lifetime_kwh(M.BASE_KWH_DAY, kwh_mean, True)),
                             flat=pct(rec, lcoe0, d_cost, M.lifetime_kwh(M.BASE_KWH_DAY, kwh_mean, False)),
                             rule=share_rule(kwh_mean)))
        print(seasonal[-1], flush=True)

    out = dict(benchmarks=bench, cases=rows, chito=chito, sweep=sweep, cold_room=cold, seasonal=seasonal)
    json.dump(out, open(M.HERE / "results" / "benchmarks.json", "w"), indent=2)
    print(json.dumps(dict(benchmarks=bench, chito=chito, cold_room=cold), indent=1))
    print([(r["case"], round(r["surplus_share"], 2), round(r["model_grow"] - r["rule_grow"], 2)) for r in rows])


if __name__ == "__main__":
    main()
