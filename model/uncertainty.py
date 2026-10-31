"""Joint uncertainty: varies all unpublished assumptions and the solar year together.

Run:  python uncertainty.py      -> results/uncertainty.json
"""
from __future__ import annotations

import json

import numpy as np

import pue_model_rmi as M
from pue_model import pv_profile
from sensitivity import apply, base_cost, chito, om_extra, six_cases
from validate_extended import CHITO_LOC

SAMPLES = 40
YEARS_PV = (2015, 2016, 2017, 2018, 2019)


def grater(pv1, seed, om_frac, kwh):
    rec = M.reconstruct_lcoe()
    community, _ = M.load_profiles()
    base_load = M.with_variability(community, seed=seed)
    M.BASE_PEAK = base_load.max()
    b_non_om, _ = base_cost(pv1, base_load, M.BASE_SYS)
    shape = np.zeros(24)
    shape[list(range(10, 15))] = kwh / 5
    a = M.augment(pv1, base_load + M.with_variability(shape, seed=seed + 2), kwh)
    d_cost = a["non_om"] - b_non_om + om_extra(a, om_frac)
    lcoe0 = (rec["non_om_lifetime_cost"] + M.OM_LIFETIME) / M.lifetime_kwh(M.BASE_KWH_DAY, 0)
    return 100 * ((rec["non_om_lifetime_cost"] + d_cost + M.OM_LIFETIME) / M.lifetime_kwh(M.BASE_KWH_DAY, kwh, True) / lcoe0 - 1)


def main():
    rng = np.random.default_rng(2026)
    pv_a = {y: pv_profile(*M.ABUJA, y) for y in YEARS_PV}
    pv_c = {y: pv_profile(*CHITO_LOC, y) for y in YEARS_PV}
    rmi = {k: 100 * (v[1] / 0.56 - 1) for k, v in M.RMI.items() if k != "no_pue"}
    u = lambda a, b: float(rng.uniform(a, b))
    rows = []
    for n in range(SAMPLES):
        fuel, res, cost = u(0.8, 1.2), u(0, 2), u(0.75, 1.25)
        ov = {"DP": dict(soc_min=u(0.10, 0.15), c_rate=u(0.25, 1.0), eta_rt=u(0.85, 0.95), dg_min_load=u(0.15, 0.35),
                         fuel_a=0.08145 * fuel, fuel_b=0.246 * fuel, reserve_load=0.10 * res, reserve_pv=0.25 * res),
              "BATT_CAL_LIFE": u(10, 20), "BATT_CYCLES": u(4000, 7000), "DG_LIFE_H": u(8000, 15000),
              "PV_COST": 200 * cost, "BATT_COST": 327 * cost, "DG_COST": 181 * cost, "INV_COST": 53 * cost,
              "DIESEL_PRICE": u(0.5, 1.5)}
        year, seed, om_frac = int(rng.choice(YEARS_PV)), int(rng.integers(1, 1000)), u(0, 0.03)
        apply(ov)
        six, genset = six_cases(pv_a[year], seed, om_frac)
        err = [abs(six[k] - rmi[k]) for k in six if k != "cold_room"]
        rows.append(dict(sample=n, year=year, mae5=float(np.mean(err)), cold_room=six["cold_room"], genset_base=genset,
                         chito=chito(pv_c[year], seed, om_frac), grater=grater(pv_a[year], seed, om_frac, 7.5),
                         hub=grater(pv_a[year], seed, om_frac, 17.5)))
        print(rows[-1], flush=True)
    apply({})
    keys = ("mae5", "cold_room", "chito", "grater", "hub")
    summary = {k: dict(min=min(r[k] for r in rows), p5=float(np.percentile([r[k] for r in rows], 5)),
                       median=float(np.median([r[k] for r in rows])),
                       p95=float(np.percentile([r[k] for r in rows], 95)), max=max(r[k] for r in rows)) for k in keys}
    json.dump(dict(summary=summary, samples=rows), open(M.HERE / "results" / "uncertainty.json", "w"), indent=2)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
