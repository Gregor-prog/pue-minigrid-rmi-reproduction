"""Shared pieces for the new tests. Imports the submitted model without changing it."""
import sys, os, json; sys.dont_write_bytecode = True
MODEL = os.environ.get("PUE_MODEL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model"))
sys.path.insert(0, MODEL)
import numpy as np, pue_model_rmi as M
from pue_model import dispatch, pv_profile
B = M.BASE_SYS; BK = ("pv_kwp", "batt_kwh", "diesel_kw", "inverter_kw")
REC = M.reconstruct_lcoe(); A = REC["non_om_lifetime_cost"]; TOTAL = A + M.OM_LIFETIME
E0 = M.lifetime_kwh(M.BASE_KWH_DAY, 0); L0 = TOTAL / E0
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
WIN = {"midday": range(10, 15), "late afternoon": range(15, 19), "evening": range(18, 22), "all day": range(24)}

def shape(hrs, kwh):
    s = np.zeros(24); s[list(hrs)] = kwh / len(hrs); return s
def one(r, i=0):
    return {k: (v[i] if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in r.items() if k != "curtail_h"}

class Case:
    """One weather year and one base-load seed."""
    def __init__(self, seed=1, year=2019, loc=None):
        self.pv = pv_profile(*(loc or M.ABUJA), year)
        com, self.pue = M.load_profiles()
        self.base = M.with_variability(com, seed); M.BASE_PEAK = self.base.max(); self.peak = self.base.max()
        r = one(dispatch(self.pv, self.base, *[B[k] for k in BK[:3]], M.DP))
        self.c0 = float(M.lifetime_non_om(r, *[B[k] for k in BK])[0]); self.r0 = r
    def inv(self, load): return B["inverter_kw"] * load.max() / self.peak

def search(pv1, load, lo, span, inv, choose="disc", rounds=4, n=(9, 9, 7)):
    """Least-cost PV/battery/genset at or above `lo`. Coarse grid over `span`, then finer grids around the best."""
    lo = np.array(lo, float); a, b = lo.copy(), lo + np.array(span, float); best = None
    for _ in range(rounds):
        g = np.meshgrid(*[np.linspace(a[j], b[j], n[j]) for j in range(3)], indexing="ij")
        p, q, d = (x.ravel() for x in g); iv = np.full_like(p, inv)
        r = dispatch(pv1, load, p, q, d, M.DP); ok = M.feasible(r)
        und = M.lifetime_non_om(r, p, q, d, iv); dis = M.npc_homer(r, p, q, d, iv)
        c = np.where(ok, dis if choose == "disc" else und, np.inf); i = int(np.argmin(c))
        assert ok.any(), "no feasible system"
        if best is None or c[i] < best["key"]:
            best = dict(key=float(c[i]), cost=float(und[i]), disc=float(dis[i]), size=(float(p[i]), float(q[i]), float(d[i])), genset=float(r["dg_kwh"][i]), fuel=float(r["fuel"][i]), curtailed=float(r["curtailed"][i]) / 365)
        step = (b - a) / (np.array(n) - 1); x = np.array(best["size"])
        a, b = np.maximum(lo, x - 1.5 * step), x + 1.5 * step
    return best

def spans(load, kwh):
    pk = load.max(); return (kwh * .7 + 1, kwh * 1.8 + 2, pk * 1.6 + .5)
def spare(cs, load, kwh, choose="disc"):
    t = cs.base + load; x = search(cs.pv, t, [B[k] for k in BK[:3]], spans(load, kwh), cs.inv(t), choose); x["add"] = x["cost"] - cs.c0; return x
def none(cs, load, kwh, choose="disc"):
    x = search(cs.pv, load, (0, 0, 0), spans(load, kwh), cs.inv(load), choose); x["add"] = x["cost"]; return x
def change(add, kwh, other=0.0, grows=True):
    return 100 * ((TOTAL + add + other) / M.lifetime_kwh(M.BASE_KWH_DAY, kwh, grows) / L0 - 1)
def m_of(cs, add, kwh, grows=True):
    return (add / (M.lifetime_kwh(M.BASE_KWH_DAY, kwh, grows) - E0)) / (cs.c0 / E0)
def save(name, obj): json.dump(obj, open(os.path.join(OUT, name + ".json"), "w"), indent=1, default=float)
