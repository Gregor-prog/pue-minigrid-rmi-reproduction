"""Out-of-sample tests beyond RMI's six single-PUE cases.

A. Absolute LCOE of RMI's 200- and 1,000-connection designs (Exhibit 5), using the
   accounting reconstructed on the 500-connection case only.
B. Genset output vs HOMER for the 200/500/1,000-connection designs (dispatch check).
C. Least-cost sizing for 200/500/1,000 connections vs HOMER's designs (sizing check).
D. Chito case study (Exhibit 25): absolute LCOE of all three published designs, and a
   true prediction of the PUE effect by augmenting the optimised community design.

Run:  python validate_extended.py
"""
import json

import numpy as np

import pue_model_rmi as M
from pue_model import dispatch, pv_profile

CHITO_LOC = (7.40, 9.60)  # ASSUMPTION: approximate location of Chito, Ukum LGA, Benue state
KVA_TO_KW = 0.8           # ASSUMPTION: genset power factor

EX5 = {  # connections: PV, batt, genset kW, inverter kW, capex, O&M, LCOE, HOMER genset kWh/yr
    200: (21.5, 45, 6.2, 4.96, 104_378, 8_750, 0.91, 4_051),
    500: (52.9, 112, 16, 12.7, 221_527, 11_275, 0.56, 1_565),
    1000: (108, 223, 31, 25.1, 418_145, 15_495, 0.45, 8_020),
}
CHITO = {  # PV, batt, genset kVA, minigrid capex, LCOE
    "baseline_as_built": (348.8, 810, 160, 844_692, 0.69),
    "baseline_optimised": (173, 297, 51.3, 563_284, 0.44),
    "pue_optimised": (238, 348, 82.5, 629_588, 0.35),
}


def one(res):
    return {k: (v[0] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in res.items() if k != "curtail_h"}


def om_lifetime(om):
    return om * sum((1 + M.OM_ESC) ** t for t in range(1, M.YEARS + 1))


def fuel_and_replacements(load, pv1, pv, batt, dg, inv):
    r = one(dispatch(pv1, load, pv, batt, dg, M.DP))
    non_om = float(M.lifetime_non_om(r, pv, batt, dg, inv)[0])
    return non_om - M.gen_capex(pv, batt, dg, inv), r


def main():
    rec = M.reconstruct_lcoe()
    pv_abuja = pv_profile(*M.ABUJA, 2019)
    community, _ = M.load_profiles()
    shape = community / community.sum()
    out = {}

    # residual: part of RMI's lifetime non-O&M cost not explained by capex + modelled fuel/replacements (500 case)
    base_load = M.with_variability(community, seed=1)
    fr500, _ = fuel_and_replacements(base_load, pv_abuja, 52.9, 112, 16, 12.7)
    residual = rec["non_om_lifetime_cost"] - EX5[500][4] - fr500
    print(f"500-connection calibration: capex 221,527 + modelled fuel/replacements {fr500:,.0f} "
          f"+ unexplained {residual:,.0f} = {rec['non_om_lifetime_cost']:,.0f}\n")

    # A + B
    print("A/B. RMI Exhibit 5 designs (absolute LCOE, US$/kWh; genset kWh/yr)")
    print(f"{'conn':>5s}{'RMI':>7s}{'pred(no resid)':>16s}{'pred(resid∝capex)':>19s}{'genset model':>14s}{'HOMER':>8s}{'unmet':>8s}")
    rows = []
    for n, (pv, b, dg, inv, capex, om, lc, homer_dg) in EX5.items():
        kwh_day = n * 0.27
        load = M.with_variability(shape * kwh_day, seed=1)
        fr, r = fuel_and_replacements(load, pv_abuja, pv, b, dg, inv)
        e = M.lifetime_kwh(kwh_day, 0)
        p0 = (capex + fr + om_lifetime(om)) / e
        p1 = (capex + fr + residual * capex / EX5[500][4] + om_lifetime(om)) / e
        rows.append(dict(connections=n, rmi=lc, pred_no_resid=p0, pred_resid=p1, genset=r["dg_kwh"],
                         homer_genset=homer_dg, unmet_frac=r["unmet"] / r["load"]))
        print(f"{n:5d}{lc:7.2f}{p0:16.3f}{p1:19.3f}{r['dg_kwh']:14,.0f}{homer_dg:8,d}{r['unmet'] / r['load']:8.2%}")
    out["exhibit5"] = rows

    # C. sizing
    print("\nC. Least-cost sizing vs HOMER (PV kW / battery kWh / genset kW)")
    sizing = []
    for n, (pv, b, dg, inv, *_ ) in EX5.items():
        load = M.with_variability(shape * n * 0.27, seed=1)
        g = np.meshgrid(np.linspace(0.5, 1.6, 23) * pv, np.linspace(0.5, 1.6, 23) * b,
                        np.linspace(0.4, 1.6, 13) * dg, indexing="ij")
        P, B, D = (x.ravel() for x in g)
        I = np.full_like(P, inv)
        res = dispatch(pv_abuja, load, P, B, D, M.DP)
        ok = M.feasible(res)
        cost = np.where(ok, M.npc_homer(res, P, B, D, I), np.inf)
        i = int(np.argmin(cost))
        sizing.append(dict(connections=n, model=(float(P[i]), float(B[i]), float(D[i])), homer=(pv, b, dg)))
        print(f"{n:5d}  model {P[i]:6.1f} / {B[i]:6.1f} / {D[i]:5.1f}    HOMER {pv:6.1f} / {b:6.1f} / {dg:5.1f}")
    out["sizing"] = sizing

    # D. Chito
    raw = json.load(open(M.SRC))["ex25_chito_kw"]
    comm = np.array(raw["right|(0.475, 0.794, 0.928)|75|ribbon"], float)
    both = np.array(raw["right|(0.0, 0.236, 0.402)|73|ribbon"], float)
    comm[0], both[0] = (comm[23] + comm[1]) / 2, (both[23] + both[1]) / 2
    pue = np.clip(both - comm, 0, None)
    n_conn = 1320
    conns = np.array(list(EX5))
    oms = np.array([v[5] for v in EX5.values()])
    k, c0 = np.polyfit(conns, oms, 1)
    om = c0 + k * n_conn
    pv_chito = pv_profile(*CHITO_LOC, 2019)
    e_comm, e_pue = comm.sum(), pue.sum()
    print(f"\nD. Chito: community {e_comm:.0f} kWh/day (1,320 x 0.27 = {1320 * 0.27:.0f}), PUE {e_pue:.0f} kWh/day, "
          f"O&M interpolated from Exhibit 5: US${om:,.0f}/yr, PV yield {pv_chito.sum() / 365:.2f} kWh/kWp/day")
    load_c = M.with_variability(comm, seed=11)
    load_p = load_c + M.with_variability(pue, seed=12)
    chito = []
    for name, (pv, b, kva, capex, lc) in CHITO.items():
        dg = kva * KVA_TO_KW
        load = load_p if name == "pue_optimised" else load_c
        inv = 1.55 * load.max()
        fr, r = fuel_and_replacements(load, pv_chito, pv, b, dg, inv)
        for grows in (False, True):
            e = M.lifetime_kwh(e_comm, e_pue if name == "pue_optimised" else 0, grows)
            p0 = (capex + fr + om_lifetime(om)) / e
            p1 = (capex + fr + residual * capex / EX5[500][4] + om_lifetime(om)) / e
            chito.append(dict(design=name, pue_grows=grows, rmi=lc, pred_no_resid=p0, pred_resid=p1,
                              unmet_frac=r["unmet"] / r["load"]))
        print(f"  {name:20s} RMI {lc:.2f}  pred {chito[-2]['pred_no_resid']:.3f}–{chito[-2]['pred_resid']:.3f} (PUE flat) "
              f"{chito[-1]['pred_no_resid']:.3f}–{chito[-1]['pred_resid']:.3f} (grows)   unmet {r['unmet'] / r['load']:.2%}")

    # true prediction: augment the optimised community design with the PUE load
    pv, b, kva, capex, _ = CHITO["baseline_optimised"]
    dg = kva * KVA_TO_KW
    span = e_pue
    g = np.meshgrid(np.linspace(0, span / 2.5, 17), np.linspace(0, span * 1.2, 13), np.linspace(0, 30, 7), indexing="ij")
    dP, dB, dD = (x.ravel() for x in g)
    inv = 1.55 * load_p.max()
    res = dispatch(pv_chito, load_p, pv + dP, b + dB, dg + dD, M.DP)
    I = np.full_like(dP, inv)
    ok = M.feasible(res)
    cost = np.where(ok, M.npc_homer(res, pv + dP, b + dB, dg + dD, I), np.inf)
    i = int(np.argmin(cost))
    r_new = {k: (v[i] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in res.items() if k != "curtail_h"}
    non_om_new = float(M.lifetime_non_om(r_new, pv + dP[i], b + dB[i], dg + dD[i], inv)[0])
    fr_old, _ = fuel_and_replacements(load_c, pv_chito, pv, b, dg, 1.55 * load_c.max())
    d_cost = non_om_new - (M.gen_capex(pv, b, dg, 1.55 * load_c.max()) + fr_old)
    print(f"\n  Prediction from optimised design + PUE: adds {dP[i]:.0f} kW PV / {dB[i]:.0f} kWh / {dD[i]:.0f} kW genset "
          f"(RMI: +65 / +51 / +25), added lifetime cost US${d_cost:,.0f}")
    pred = {}
    for grows in (False, True):
        e0 = M.lifetime_kwh(e_comm, 0)
        e1 = M.lifetime_kwh(e_comm, e_pue, grows)
        base_total = 0.44 * e0  # anchor on RMI's published optimised-baseline LCOE
        lc_new = (base_total + d_cost) / e1
        pred["grows" if grows else "flat"] = dict(lcoe=lc_new, d_pct=100 * (lc_new / 0.44 - 1))
        print(f"  PUE {'grows' if grows else 'flat '}: predicted LCOE {lc_new:.3f} ({100 * (lc_new / 0.44 - 1):+.1f}%)   "
              f"RMI 0.35 ({100 * (0.35 / 0.44 - 1):+.1f}%; rounding band {100 * (0.345 / 0.445 - 1):+.1f} … {100 * (0.355 / 0.435 - 1):+.1f}%)")
        best = 100 * (e0 / e1 - 1)
        print(f"     max possible reduction if PUE served free: {best:+.1f}%")
    out["chito"] = dict(designs=chito, prediction=pred, added=(float(dP[i]), float(dB[i]), float(dD[i])),
                        d_cost=d_cost, om=om, e_comm=e_comm, e_pue=e_pue)
    json.dump(out, open(M.HERE / "results" / "validation_extended.json", "w"), indent=2, default=float)


if __name__ == "__main__":
    main()
