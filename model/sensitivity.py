"""One-at-a-time sensitivity of the main results to every assumption RMI does not publish.

For each variant: MAE on the five non-cold-room single-PUE cases, the cold-room prediction,
and the Chito multi-PUE prediction (all with PUE energy growing, the primary variant).
The consistency bounds (Table 4 of the paper) use only the reconstructed accounting and are
unaffected by these assumptions.

Run:  python sensitivity.py      -> results/sensitivity.json
"""
import json
from dataclasses import replace

import numpy as np

import pue_model_rmi as M
from pue_model import dispatch, pv_profile

BASE = dict(DP=M.DP, BATT_CAL_LIFE=M.BATT_CAL_LIFE, BATT_CYCLES=M.BATT_CYCLES, DG_LIFE_H=M.DG_LIFE_H,
            PV_COST=M.PV_COST, BATT_COST=M.BATT_COST, DG_COST=M.DG_COST, INV_COST=M.INV_COST,
            DIESEL_PRICE=M.DIESEL_PRICE)

VARIANTS = [  # (label, overrides, extra)
    ("Baseline assumptions", {}, {}),
    ("Battery calendar life 10 yr", {"BATT_CAL_LIFE": 10.0}, {}),
    ("Battery calendar life 20 yr", {"BATT_CAL_LIFE": 20.0}, {}),
    ("Battery cycle life 4,000", {"BATT_CYCLES": 4000}, {}),
    ("Battery min. charge 20%", {"DP": dict(soc_min=0.20)}, {}),
    ("Battery power 0.25C", {"DP": dict(c_rate=0.25)}, {}),
    ("Battery power 1C", {"DP": dict(c_rate=1.0)}, {}),
    ("Round-trip efficiency 85%", {"DP": dict(eta_rt=0.85)}, {}),
    ("Round-trip efficiency 95%", {"DP": dict(eta_rt=0.95)}, {}),
    ("Genset min. load 15%", {"DP": dict(dg_min_load=0.15)}, {}),
    ("Genset min. load 35%", {"DP": dict(dg_min_load=0.35)}, {}),
    ("Fuel use −20%", {"DP": dict(fuel_a=0.08145 * 0.8, fuel_b=0.246 * 0.8)}, {}),
    ("Fuel use +20%", {"DP": dict(fuel_a=0.08145 * 1.2, fuel_b=0.246 * 1.2)}, {}),
    ("No operating reserve", {"DP": dict(reserve_load=0.0, reserve_pv=0.0)}, {}),
    ("Double operating reserve", {"DP": dict(reserve_load=0.20, reserve_pv=0.50)}, {}),
    ("Genset life 8,000 h", {"DG_LIFE_H": 8000}, {}),
    ("Equipment costs −25%", {"PV_COST": 150.0, "BATT_COST": 245.25, "DG_COST": 135.75, "INV_COST": 39.75}, {}),
    ("Equipment costs +25%", {"PV_COST": 250.0, "BATT_COST": 408.75, "DG_COST": 226.25, "INV_COST": 66.25}, {}),
    ("Diesel US$0.50/L", {"DIESEL_PRICE": 0.50}, {}),
    ("Diesel US$1.50/L", {"DIESEL_PRICE": 1.50}, {}),
    ("Solar yield −10%", {}, {"pv_scale": 0.9}),
    ("Solar yield +10%", {}, {"pv_scale": 1.1}),
    ("Different random load year (seed 2)", {}, {"seed": 2}),
    ("Different random load year (seed 3)", {}, {"seed": 3}),
    ("Added O&M: 3%/yr of added equipment cost", {}, {"om_frac": 0.03}),
]


def apply(overrides):
    for k, v in BASE.items():
        setattr(M, k, v)
    for k, v in overrides.items():
        setattr(M, k, replace(BASE["DP"], **v) if k == "DP" else v)


def om_extra(a, frac):
    if not frac:
        return 0.0
    added = a["d_pv"] * M.PV_COST + a["d_batt"] * M.BATT_COST + a["d_dg"] * M.DG_COST
    return frac * added * sum((1 + M.OM_ESC) ** t for t in range(1, M.YEARS + 1))


def base_cost(pv1, load, sysd):
    r = dispatch(pv1, load, sysd["pv_kwp"], sysd["batt_kwh"], sysd["diesel_kw"], M.DP)
    one = {k: (v[0] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in r.items() if k != "curtail_h"}
    return float(M.lifetime_non_om(one, sysd["pv_kwp"], sysd["batt_kwh"], sysd["diesel_kw"], sysd["inverter_kw"])[0]), one


def six_cases(pv1, seed, om_frac):
    rec = M.reconstruct_lcoe()
    community, pue = M.load_profiles()
    base_load = M.with_variability(community, seed=seed)
    M.BASE_PEAK = base_load.max()
    b_non_om, b = base_cost(pv1, base_load, M.BASE_SYS)
    lcoe0 = (rec["non_om_lifetime_cost"] + M.OM_LIFETIME) / M.lifetime_kwh(M.BASE_KWH_DAY, 0)
    out = {}
    for case in [k for k in M.RMI if k != "no_pue"]:
        kwh = M.RMI[case][0]
        a = M.augment(pv1, base_load + M.with_variability(pue[case], seed=seed + 1), kwh)
        d_cost = a["non_om"] - b_non_om + om_extra(a, om_frac)
        e = M.lifetime_kwh(M.BASE_KWH_DAY, kwh, True)
        out[case] = 100 * ((rec["non_om_lifetime_cost"] + d_cost + M.OM_LIFETIME) / e / lcoe0 - 1)
    return out, float(b["dg_kwh"])


def chito(pv_chito, seed, om_frac):
    raw = json.load(open(M.SRC))["ex25_chito_kw"]
    comm = np.array(raw["right|(0.475, 0.794, 0.928)|75|ribbon"], float)
    both = np.array(raw["right|(0.0, 0.236, 0.402)|73|ribbon"], float)
    comm[0], both[0] = (comm[23] + comm[1]) / 2, (both[23] + both[1]) / 2
    pue = np.clip(both - comm, 0, None)
    load_c = M.with_variability(comm, seed=seed + 10)
    load_p = load_c + M.with_variability(pue, seed=seed + 11)
    pv, b, dg = 173.0, 297.0, 51.3 * 0.8
    inv_c, inv_p = 1.55 * load_c.max(), 1.55 * load_p.max()
    old, _ = base_cost(pv_chito, load_c, dict(pv_kwp=pv, batt_kwh=b, diesel_kw=dg, inverter_kw=inv_c))
    g = np.meshgrid(np.linspace(0, pue.sum() / 2.5, 17), np.linspace(0, pue.sum() * 1.2, 13),
                    np.linspace(0, 30, 7), indexing="ij")
    dP, dB, dD = (x.ravel() for x in g)
    res = dispatch(pv_chito, load_p, pv + dP, b + dB, dg + dD, M.DP)
    cost = np.where(M.feasible(res), M.npc_homer(res, pv + dP, b + dB, dg + dD, np.full_like(dP, inv_p)), np.inf)
    i = int(np.argmin(cost))
    r = {k: (v[i] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in res.items() if k != "curtail_h"}
    new = float(M.lifetime_non_om(r, pv + dP[i], b + dB[i], dg + dD[i], inv_p)[0])
    a = dict(d_pv=dP[i], d_batt=dB[i], d_dg=dD[i])
    d_cost = new - old + om_extra(a, om_frac)
    e0, e1 = M.lifetime_kwh(comm.sum(), 0), M.lifetime_kwh(comm.sum(), pue.sum(), True)
    return 100 * (((0.44 * e0 + d_cost) / e1) / 0.44 - 1)


def main():
    pv_abuja = pv_profile(*M.ABUJA, 2019)
    from validate_extended import CHITO_LOC
    pv_ch = pv_profile(*CHITO_LOC, 2019)
    rmi = {k: 100 * (v[1] / 0.56 - 1) for k, v in M.RMI.items() if k != "no_pue"}
    rows = []
    for label, ov, ex in VARIANTS:
        apply(ov)
        s = ex.get("pv_scale", 1.0)
        seed = ex.get("seed", 1)
        six, genset = six_cases(pv_abuja * s, seed, ex.get("om_frac", 0))
        ch = chito(pv_ch * s, seed, ex.get("om_frac", 0))
        err = [abs(six[k] - rmi[k]) for k in six if k != "cold_room"]
        row = dict(variant=label, mae5=float(np.mean(err)), max5=float(np.max(err)), cold_room=six["cold_room"],
                   chito=ch, genset_base=genset, cases=six)
        rows.append(row)
        print(f"{label:42s} MAE5 {row['mae5']:5.2f}  max5 {row['max5']:5.2f}  cold {row['cold_room']:6.1f}%  "
              f"Chito {ch:6.1f}%  genset {genset:6.0f}", flush=True)
    apply({})
    json.dump(rows, open(M.HERE / "results" / "sensitivity.json", "w"), indent=2)


if __name__ == "__main__":
    main()
