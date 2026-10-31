"""Surplus-absorption model run on RMI (2024) published inputs.

Every input comes from RMI's report Harvesting Sunshine (2024) except where marked
ASSUMPTION (dispatch technicalities RMI does not publish):

  - Hourly loads: digitised from the report's vector charts (../sources/digitize_rmi.py):
    community load = Exhibit 23 HOMER input; PUE shapes = Exhibits 9, 12, 15, 19, 22,
    scaled to the daily energies RMI states in Section 4.
  - Location Abuja, 0% capacity shortage, 10% day-to-day / 20% hour-to-hour load
    variability, 20% discount rate, 2% inflation (Appendix A).
  - Unit costs PV $200/kWp, battery $327/kWh, inverter $53/kW, genset $181/kW,
    diesel $1.01/L, 4%/yr PV and battery cost decline, 5%/yr O&M escalation,
    2%/yr non-PUE load growth (Appendix A).
  - LCOE accounting reconstructed from Appendix B (see reconstruct_lcoe()): undiscounted
    20-year costs / 20-year energy, which reproduces all five published O&M-sensitivity
    LCOEs to within $0.004/kWh.

Run:  python pue_model_rmi.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from pue_model import DispatchParams, dispatch, pv_profile

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "sources" / "rmi_profiles_raw.json"
YEARS = 20

# --- RMI Appendix A ---------------------------------------------------------------
ABUJA = (9.06, 7.49)
PV_COST, BATT_COST, INV_COST, DG_COST = 200.0, 327.0, 53.0, 181.0
DIESEL_PRICE = 1.01
TECH_DECLINE = 0.04
OM_BASE, OM_ESC = 11_275.0, 0.05
LOAD_GROWTH = 0.02
HOMER_RATE = (0.20 - 0.02) / 1.02          # real discount rate HOMER optimises on
BASE_CAPEX = 221_527.0
BASE_SYS = dict(pv_kwp=52.9, batt_kwh=112.0, diesel_kw=16.0, inverter_kw=12.7)
BASE_KWH_DAY = 500 * 0.27                    # Section 2.1: 500 connections x ACPU

# Exhibits 23 and 24
RMI = {
    #               kWh/day  LCOE   PV    DG   batt  inverter
    "no_pue":        (0.0,   0.56, 52.9, 16, 112, 12.7),
    "wet_grinder":   (0.9,   0.56, 54.3, 16, 112, 12.3),
    "e_two_wheeler": (1.3,   0.56, 54.1, 16, 112, 12.6),
    "hammer_mill":   (2.0,   0.56, 58.7, 17, 112, 12.4),
    "rice_mill":     (6.2,   0.54, 56.7, 17, 114, 12.7),
    "oil_palm":      (20.0,  0.49, 67.2, 22, 114, 13.8),
    "cold_room":     (34.0,  0.42, 68.4, 20, 129, 15.3),
}
SHAPE_KEY = {"wet_grinder": "ex15_wet_grinder_kw", "e_two_wheeler": "ex12_e2w_kw",
             "hammer_mill": "ex15_hammer_mill_kw", "rice_mill": "ex22_rice_mill_kw",
             "oil_palm": "ex19_oil_palm_kw", "cold_room": "ex9_cold_room_kw"}
V1 = {"wet_grinder": -0.5, "e_two_wheeler": -0.7, "hammer_mill": -1.0,
      "rice_mill": -3.1, "oil_palm": -9.0, "cold_room": -5.6}

# ASSUMPTION: dispatch details not published by RMI (HOMER generic defaults where known)
DP = DispatchParams(soc_min=0.10, eta_rt=0.90, c_rate=0.5, dg_min_load=0.25,
                    fuel_a=0.08145, fuel_b=0.246, reserve_load=0.10, reserve_pv=0.25)  # HOMER default reserve
BATT_CAL_LIFE = 15.0     # ASSUMPTION: LFP float life, years
BATT_CYCLES = 7000       # Appendix A: 7,000 cycles to 90% DoD
DG_LIFE_H = 15_000       # ASSUMPTION
INV_LIFE = 10.0          # ASSUMPTION


# --- LCOE reconstruction from Appendix B ---------------------------------------------
def reconstruct_lcoe():
    """Fit LCOE(g) = (A + sum_t OM*(1+g)^t) / E over RMI's five O&M-escalation cases."""
    target = {0.0: 0.42, 0.05: 0.56, 0.10: 0.83, 0.15: 1.34, 0.20: 2.34}
    s = {g: sum((1 + g) ** t for t in range(1, YEARS + 1)) for g in target}
    X = np.array([[1.0, s[g]] for g in target])
    y = np.array(list(target.values()))
    (a, b), *_ = np.linalg.lstsq(X, y, rcond=None)
    e_total = OM_BASE / b
    growth = sum((1 + LOAD_GROWTH) ** (t - 1) for t in range(1, YEARS + 1))
    return dict(non_om_lifetime_cost=a * e_total, lifetime_kwh=e_total,
                implied_kwh_day=e_total / growth / 365,
                max_abs_residual=float(np.abs(X @ [a, b] - y).max()))


OM_LIFETIME = OM_BASE * sum((1 + OM_ESC) ** t for t in range(1, YEARS + 1))


def lifetime_kwh(base_kwh_day, pue_kwh_day, pue_grows=False):
    g = [(1 + LOAD_GROWTH) ** (t - 1) for t in range(1, YEARS + 1)]
    pue = sum(g) if pue_grows else YEARS
    return 365 * (base_kwh_day * sum(g) + pue_kwh_day * pue)


# --- loads -------------------------------------------------------------------------
def with_variability(shape_kw, seed):
    """HOMER-style synthetic year: 10% day-to-day and 20% hour-to-hour noise."""
    rng = np.random.default_rng(seed)
    days = 365
    day = rng.normal(1, 0.10, days)[:, None]
    hour = rng.normal(1, 0.20, (days, 24))
    return np.clip(np.asarray(shape_kw)[None, :] * day * hour, 0, None).ravel()


def load_profiles():
    raw = json.load(open(SRC))
    community = np.array(raw["ex23_homer_inputs_kw"]["cold_room"]["(0.458, 0.697, 0.814)|74"])
    community *= BASE_KWH_DAY / community.sum()
    pue = {}
    for k, key in SHAPE_KEY.items():
        s = np.clip(np.array(raw[key]), 0, None)
        pue[k] = s * RMI[k][0] / s.sum()
    return community, pue


# --- costs -------------------------------------------------------------------------
def gen_capex(pv, batt, dg, inv):
    return pv * PV_COST + batt * BATT_COST + dg * DG_COST + inv * INV_COST


def lifetime_non_om(res, pv, batt, dg, inv):
    """Undiscounted 20-year capex + fuel + replacements for generation assets."""
    pv, batt, dg, inv = (np.atleast_1d(np.asarray(x, float)) for x in (pv, batt, dg, inv))
    fuel = res["fuel"] * DIESEL_PRICE * YEARS
    batt_life = np.minimum(BATT_CAL_LIFE, BATT_CYCLES * batt * (1 - DP.soc_min) / np.maximum(res["throughput"], 1e-9))
    dg_life = np.clip(DG_LIFE_H / np.maximum(res["dg_hours"], 1e-9), 1, 1e3)

    def repl(cost, life, decline):
        total = np.zeros(np.broadcast(cost, life).shape)
        for k in range(1, YEARS + 1):
            t = k * life
            total += np.where(t < YEARS, cost * (1 - decline) ** np.minimum(t, YEARS), 0.0)
        return total
    return (gen_capex(pv, batt, dg, inv) + fuel
            + repl(batt * BATT_COST, batt_life, TECH_DECLINE)
            + repl(dg * DG_COST, dg_life, 0.0)
            + repl(inv * INV_COST, np.full_like(inv, INV_LIFE), 0.0))


def npc_homer(res, pv, batt, dg, inv):
    """Discounted NPC at HOMER's real rate, used only to choose the least-cost design."""
    r = HOMER_RATE
    pva = (1 - (1 + r) ** -YEARS) / r
    batt_life = np.minimum(BATT_CAL_LIFE, BATT_CYCLES * batt * (1 - DP.soc_min) / np.maximum(res["throughput"], 1e-9))
    batt_repl = np.where(batt_life < YEARS, batt * BATT_COST * (1 - TECH_DECLINE) ** batt_life / (1 + r) ** batt_life, 0)
    dg_life = np.clip(DG_LIFE_H / np.maximum(res["dg_hours"], 1e-9), 1, 1e3)
    dg_repl = np.where(dg_life < YEARS, dg * DG_COST / (1 + r) ** dg_life, 0)
    return gen_capex(pv, batt, dg, inv) + res["fuel"] * DIESEL_PRICE * pva + batt_repl + dg_repl


# --- model -------------------------------------------------------------------------
def feasible(res):
    """HOMER's 0% capacity shortage: no unmet load and no operating-reserve shortfall."""
    return (res["unmet"] <= 1e-6 * res["load"]) & (res["reserve_short"] <= 1e-6 * res["load"])


def inverter_for(load):
    return BASE_SYS["inverter_kw"] * load.max() / BASE_PEAK


def augment(pv1, load, pue_kwh_day, dg_max=8.0):
    span = max(pue_kwh_day, 1.0)
    g = np.meshgrid(np.linspace(0, 1.0 * span / 3.0 + 1, 15), np.linspace(0, 1.5 * span + 2, 13),
                    np.linspace(0, dg_max, int(dg_max) + 1), indexing="ij")
    dpv, db, dd = (x.ravel() for x in g)
    pv, b, d = BASE_SYS["pv_kwp"] + dpv, BASE_SYS["batt_kwh"] + db, BASE_SYS["diesel_kw"] + dd
    inv = np.full_like(pv, inverter_for(load))
    res = dispatch(pv1, load, pv, b, d, DP)
    ok = feasible(res)
    cost = np.where(ok, npc_homer(res, pv, b, d, inv), np.inf)
    i = int(np.argmin(cost))
    one = {k: (v[i] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in res.items() if k != "curtail_h"}
    return dict(d_pv=float(dpv[i]), d_batt=float(db[i]), d_dg=float(dd[i]), inverter=float(inv[i]),
                feasible=bool(ok.any()),
                non_om=float(lifetime_non_om(one, pv[i], b[i], d[i], inv[i])[0]),
                genset_kwh=float(one["dg_kwh"]), fuel_l=float(one["fuel"]), curtailed=float(one["curtailed"]))


def at_rmi_capacity(pv1, load, case):
    _, _, pv, dg, batt, inv = RMI[case]
    res = dispatch(pv1, load, pv, batt, dg, DP)
    one = {k: (v[0] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in res.items() if k != "curtail_h"}
    return float(lifetime_non_om(one, pv, batt, dg, inv)[0]), float(one["unmet"] / one["load"])


def main():
    global BASE_PEAK
    rec = reconstruct_lcoe()
    pv1 = pv_profile(*ABUJA, 2019)
    community, pue = load_profiles()
    base_load = with_variability(community, seed=1)
    BASE_PEAK = base_load.max()

    b = dispatch(pv1, base_load, BASE_SYS["pv_kwp"], BASE_SYS["batt_kwh"], BASE_SYS["diesel_kw"], DP)
    base_model_non_om = float(lifetime_non_om({k: v[0] if isinstance(v, np.ndarray) and v.ndim == 1 else v
                                               for k, v in b.items() if k != "curtail_h"},
                                              *[BASE_SYS[k] for k in ("pv_kwp", "batt_kwh", "diesel_kw", "inverter_kw")])[0])
    print(f"PV yield Abuja: {pv1.sum() / 365:.2f} kWh/kWp/day")
    print(f"LCOE reconstruction: lifetime non-O&M cost ${rec['non_om_lifetime_cost']:,.0f}, "
          f"implied load {rec['implied_kwh_day']:.1f} kWh/day, max residual ${rec['max_abs_residual']:.4f}/kWh")
    print(f"Baseline dispatch: unmet {b["unmet"][0]:.1f} kWh/yr, reserve shortfall {b["reserve_short"][0]:.1f} kWh/yr, genset {b['dg_kwh'][0]:,.0f} kWh/yr (HOMER 1,565), "
          f"curtailed {b['curtailed'][0] / 365:.1f} kWh/day; modelled lifetime non-O&M ${base_model_non_om:,.0f} "
          f"vs reconstructed ${rec['non_om_lifetime_cost']:,.0f}")

    e0 = lifetime_kwh(BASE_KWH_DAY, 0)
    lcoe0 = (rec["non_om_lifetime_cost"] + OM_LIFETIME) / e0
    print(f"Baseline LCOE (reconstructed): ${lcoe0:.3f}/kWh (RMI 0.56)\n")

    rows = []
    for case in [k for k in RMI if k != "no_pue"]:
        kwh, rmi_lcoe, *_ = RMI[case]
        load = base_load + with_variability(pue[case], seed=2)
        a = augment(pv1, load, kwh)
        d_cost = a["non_om"] - base_model_non_om
        rmi_cap_cost, rmi_cap_unmet = at_rmi_capacity(pv1, load, case)
        out = dict(case=case, kwh_day=kwh, rmi_lcoe=rmi_lcoe,
                   rmi_d_pct=100 * (rmi_lcoe / 0.56 - 1),
                   rmi_band=(100 * ((rmi_lcoe - 0.005) / 0.565 - 1), 100 * ((rmi_lcoe + 0.005) / 0.555 - 1)),
                   **a, d_cost=d_cost, rmi_cap_d_cost=rmi_cap_cost - base_model_non_om,
                   rmi_cap_unmet=rmi_cap_unmet, v1=V1[case])
        for grows in (False, True):
            e = lifetime_kwh(BASE_KWH_DAY, kwh, grows)
            tag = "grow" if grows else "flat"
            out[f"lcoe_{tag}"] = (rec["non_om_lifetime_cost"] + d_cost + OM_LIFETIME) / e
            out[f"d_pct_{tag}"] = 100 * (out[f"lcoe_{tag}"] / lcoe0 - 1)
            out[f"rmi_cap_lcoe_{tag}"] = (rec["non_om_lifetime_cost"] + out["rmi_cap_d_cost"] + OM_LIFETIME) / e
        rows.append(out)

    hdr = f"{'case':14s}{'kWh/d':>6s}{'RMI':>7s}{'band':>15s}{'model':>7s}{'model*':>8s}{'v1':>6s}  {'+PV/+batt/+DG model':>22s}  {'RMI':>16s}"
    print(hdr)
    for r in rows:
        _, _, pv, dg, bt, _ = RMI[r["case"]]
        print(f"{r['case']:14s}{r['kwh_day']:6.1f}{r['rmi_d_pct']:7.1f} [{r['rmi_band'][0]:5.1f},{r['rmi_band'][1]:5.1f}]"
              f"{r['d_pct_flat']:7.1f}{r['d_pct_grow']:8.1f}{r['v1']:6.1f}  "
              f"{r['d_pv']:5.1f}/{r['d_batt']:5.1f}/{r['d_dg']:4.1f}  {pv - 52.9:5.1f}/{bt - 112:5.1f}/{dg - 16:4.1f}")
    print("model = PUE energy flat over 20 years (Appendix A: only non-PUE load grows); model* = PUE also grows 2%/yr")

    names = [r["case"] for r in rows]
    x = np.array([r["kwh_day"] for r in rows])
    y = np.array([r["rmi_d_pct"] for r in rows])
    lin = np.array([(np.delete(x, j) @ np.delete(y, j)) / (np.delete(x, j) @ np.delete(x, j)) * x[j] for j in range(len(x))])
    day = np.array([n != "cold_room" for n in names])

    def skill(pred):
        e = pred - y
        inband = np.mean([(lo - 1e-9) <= p <= (hi + 1e-9) for p, (lo, hi) in zip(pred, [r["rmi_band"] for r in rows])])
        return dict(mae_all=float(np.abs(e).mean()), mae_5=float(np.abs(e[day]).mean()),
                    bias=float(e.mean()), max_abs=float(np.abs(e).max()), within_rounding=float(inband))
    summary = {"zero_change": skill(np.zeros_like(y)), "proportional_rule_loo": skill(lin),
               "static_incremental": skill(np.array([r["v1"] for r in rows])),
               "model_rmi_inputs": skill(np.array([r["d_pct_flat"] for r in rows])),
               "model_rmi_inputs_pue_grows": skill(np.array([r["d_pct_grow"] for r in rows])),
               "rmi_capacities_in_model_accounting": skill(np.array([100 * (r["rmi_cap_lcoe_flat"] / lcoe0 - 1) for r in rows]))}
    print("\nSkill (pp): MAE all | MAE excl. cold room | bias | max | share within RMI rounding band")
    for k, s in summary.items():
        print(f"  {k:36s}{s['mae_all']:6.2f} {s['mae_5']:6.2f} {s['bias']:+6.2f} {s['max_abs']:6.2f}   {s['within_rounding']:.0%}")

    (HERE / "results").mkdir(exist_ok=True)
    json.dump(dict(reconstruction=rec, baseline=dict(lcoe=lcoe0, genset_kwh=float(b["dg_kwh"][0]),
                                                     curtailed_kwh_day=float(b["curtailed"][0] / 365),
                                                     unmet_kwh=float(b["unmet"][0]),
                                                     model_non_om=base_model_non_om),
                   cases=rows, summary=summary),
              open(HERE / "results" / "results_rmi_inputs.json", "w"), indent=2)


BASE_PEAK = 1.0

# Cassava grating: specific energy = motor kW x load factor / throughput (t/h)
GRATERS = {  # name: (motor kW, throughput t/h, average motor loading, source)
    "small_0.75kW": (0.75, 0.173, 0.7, "Adeyeye et al. 2026: 1 hp motor, 173 kg/h"),
    "nigeria_5kW": (5.0, 1.0, 0.7, "RMI/Deloitte 2020: 5 kW, 1,000 kg/h catalogue grater used in Nigerian survey"),
    "nigeria_5kW_full": (5.0, 1.0, 1.0, "Same grater at full motor rating (upper bound)"),
}
WINDOWS = {"morning_07_11": range(7, 11), "midday_10_15": range(10, 15), "evening_15_19": range(15, 19)}


def cassava(tonnes=(0.6, 2.14, 5.0)):  # 2.14 t/day = 782 t/yr surveyed per grater (RMI/Deloitte 2020)
    global BASE_PEAK
    rec = reconstruct_lcoe()
    pv1 = pv_profile(*ABUJA, 2019)
    community, _ = load_profiles()
    base_load = with_variability(community, seed=1)
    BASE_PEAK = base_load.max()
    b = dispatch(pv1, base_load, BASE_SYS["pv_kwp"], BASE_SYS["batt_kwh"], BASE_SYS["diesel_kw"], DP)
    base_non_om = float(lifetime_non_om({k: v[0] if isinstance(v, np.ndarray) and v.ndim == 1 else v
                                         for k, v in b.items() if k != "curtail_h"},
                                        *[BASE_SYS[k] for k in ("pv_kwp", "batt_kwh", "diesel_kw", "inverter_kw")])[0])
    lcoe0 = (rec["non_om_lifetime_cost"] + OM_LIFETIME) / lifetime_kwh(BASE_KWH_DAY, 0)
    rows = []
    for g, (kw, tph, lf, src) in GRATERS.items():
        se = kw * lf / tph
        for t in tonnes:
            kwh = se * t
            for w, hrs in WINDOWS.items():
                shape = np.zeros(24)
                shape[list(hrs)] = kwh / len(hrs)
                a = augment(pv1, base_load + with_variability(shape, seed=3), kwh)
                d_cost = a["non_om"] - base_non_om
                r = dict(grater=g, kwh_per_t=se, tonnes_day=t, kwh_day=kwh, window=w, d_pv=a["d_pv"],
                         d_batt=a["d_batt"], d_dg=a["d_dg"], genset_kwh=a["genset_kwh"], d_cost=d_cost)
                for grows in (False, True):
                    e = lifetime_kwh(BASE_KWH_DAY, kwh, grows)
                    r["d_pct_" + ("grow" if grows else "flat")] = 100 * ((rec["non_om_lifetime_cost"] + d_cost + OM_LIFETIME) / e / lcoe0 - 1)
                rows.append(r)
                print(f"{g:16s} {se:4.2f} kWh/t {t:3.1f} t/d {kwh:5.1f} kWh/d {w:14s} "
                      f"dLCOE flat {r['d_pct_flat']:6.2f}% grow {r['d_pct_grow']:6.2f}%  +PV {a['d_pv']:4.1f} +batt {a['d_batt']:4.1f} +DG {a['d_dg']:3.1f} genset {a['genset_kwh']:6.0f}")
    json.dump(rows, open(HERE / "results" / "cassava_rmi_inputs.json", "w"), indent=2)

if __name__ == "__main__":
    import sys
    cassava() if "--cassava" in sys.argv else main()
