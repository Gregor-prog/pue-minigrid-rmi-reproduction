"""Extract hourly load profiles from the vector charts in RMI (2024) Harvesting Sunshine.

Charts in the PDF are vector paths, so values are recovered from path coordinates
using each chart's own axis tick labels for calibration (no manual digitising).
"""
import json
import warnings

import numpy as np
import pdfplumber

warnings.filterwarnings("ignore")
PDF = "RMI_Harvesting_Sunshine_2024.pdf"


def crossings(pts, x):
    """y-values where the polygon (control polygon of the path) crosses vertical line x."""
    ys = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (x1 - x) * (x2 - x) <= 0 and x1 != x2:
            ys.append(y1 + (y2 - y1) * (x - x1) / (x2 - x1))
    return ys


def sample(curve, x_of_hour, y_to_kw, mode):
    out = []
    for h in range(24):
        x = x_of_hour(min(max(h, 0.02), 22.98)) if mode != "points" else None
        if mode == "points":                       # one vertex per hour
            out.append(y_to_kw(curve["pts"][h][1]))
            continue
        ys = crossings(curve["pts"], x)
        if not ys:
            out.append(np.nan)
            continue
        top = y_to_kw(min(ys))
        out.append(top if mode == "area" else (y_to_kw(min(ys)) + y_to_kw(max(ys))) / 2)
    return np.array(out)


def axis(y0_pdf, y0_val, y1_pdf, y1_val, x0_pdf, x0_h, x1_pdf, x1_h):
    ky = (y1_val - y0_val) / (y1_pdf - y0_pdf)
    kx = (x1_pdf - x0_pdf) / (x1_h - x0_h)
    return (lambda h: x0_pdf + (h - x0_h) * kx), (lambda y: y0_val + (y - y0_pdf) * ky)


def curves(page, min_pts=10):
    return [c for c in page.curves if len(c["pts"]) >= min_pts]


def color(c):
    v = c.get("non_stroking_color") if c.get("fill") else c.get("stroking_color")
    return tuple(round(float(t), 3) for t in v) if isinstance(v, (list, tuple)) else v


def main():
    pdf = pdfplumber.open(PDF)
    res = {}

    # Exhibit 4 (p19): per-connection profiles, 11 communities + weighted mean, one vertex per hour
    p = pdf.pages[18]
    xh, yk = axis(472.3, 0.0, 141.4, 0.04, 178.3, 0, 178.3 + 15.36 * 23, 23)
    ex4 = {str(color(c)): sample(c, xh, yk, "points").tolist() for c in curves(p) if len(c["pts"]) == 24}
    res["ex4_per_connection_kw"] = ex4

    # Exhibit 9 (p27): walk-in cold room, area chart
    p = pdf.pages[26]
    xh, yk = axis(315.25, 0.0, 117.75, 2.0, 173.5, 0, 523.7, 21)
    c = max(curves(p), key=lambda c: len(c["pts"]))
    res["ex9_cold_room_kw"] = sample(c, xh, yk, "area").tolist()

    # Exhibit 19 (p44): oil palm mini-factory
    p = pdf.pages[43]
    xh, yk = axis(231.3, 0.0, 110.1, 2.5, 172.7, 0, 533.6, 21)
    c = max(curves(p), key=lambda c: len(c["pts"]))
    res["ex19_oil_palm_kw"] = sample(c, xh, yk, "area").tolist()

    # Exhibit 22 (p49): rice mill
    p = pdf.pages[48]
    xh, yk = axis(317.1, 0.0, 121.1, 0.5, 178.1, 0, 529.9, 21)
    c = max(curves(p), key=lambda c: len(c["pts"]))
    res["ex22_rice_mill_kw"] = sample(c, xh, yk, "area").tolist()

    # Exhibit 12 (p32): electric two-wheeler charging
    p = pdf.pages[31]
    xh, yk = axis(445.8, 0.0, 232.2, 0.18, 178.4, 0, 533.8, 21)
    c = max(curves(p), key=lambda c: len(c["pts"]))
    res["ex12_e2w_kw"] = sample(c, xh, yk, "area").tolist()

    # Exhibit 15 (p38): hammer mill (left panel) and wet grinder (right panel), dark series
    p = pdf.pages[37]
    left = [c for c in curves(p) if c["x0"] < 370]
    right = [c for c in curves(p) if c["x0"] >= 370]
    xh, yk = axis(285.5, 0.0, 132.8, 0.4, 165.8, 0, 336.5, 20)
    res["ex15_hammer_mill_kw"] = sample(max(left, key=lambda c: len(c["pts"])), xh, yk, "area").tolist()
    xh, yk = axis(285.5, 0.0, 132.8, 0.4, 426.8, 6, 559.8, 22)
    res["ex15_wet_grinder_kw"] = sample(max(right, key=lambda c: len(c["pts"])), xh, yk, "area").tolist()

    # Exhibit 23 (p52): HOMER input loads, community and community + PUE, 6 panels
    p = pdf.pages[51]
    panels = {  # name: (x of 00:00 label, x of 09:00 label, y of 0 kW, y of 7.5 kW)
        "cold_room": (168.3, 217.4, 278.2, 182.7), "e_two_wheeler": (322.5, 356.4, 278.2, 182.7),
        "hammer_mill": (461.5, 495.4, 278.2, 182.7), "wet_grinder": (168.3, 217.4, 477.9, 382.4),
        "oil_palm": (322.5, 356.4, 477.9, 382.4), "rice_mill": (461.5, 495.4, 477.9, 382.4),
    }
    ex23 = {}
    for name, (x0, x9, y0, y75) in panels.items():
        xh, yk = axis(y0, 0.0, y75, 7.5, x0, 0, x9, 9)
        inside = [c for c in curves(p) if c["x0"] >= x0 - 12 and c["x1"] <= x0 + 140
                  and c["bottom"] <= y0 + 2 and c["top"] >= y75 - 40]
        ex23[name] = {f"{color(c)}|{len(c['pts'])}": sample(c, xh, yk, "ribbon" if c["bottom"] < y0 - 5 else "area").tolist()
                      for c in inside}
    res["ex23_homer_inputs_kw"] = ex23

    # Exhibit 5 (p20): 500-connection baseline (middle panel), ribbon in dark blue
    p = pdf.pages[19]
    xh, yk = axis(471.7, 0.0, 351.8, 15.0, 318.4, 0, 351.6, 9)
    ex5 = {f"{color(c)}|{len(c['pts'])}": sample(c, xh, yk, "ribbon" if c["bottom"] < 470 else "area").tolist()
           for c in curves(p) if 300 <= c["x0"] <= 310}
    res["ex5_500conn_kw"] = ex5

    json.dump(res, open("rmi_profiles_raw.json", "w"), indent=1)

    def show(label, arr):
        a = np.array(arr, float)
        print(f"{label:42s} sum={np.nansum(a):7.1f} kWh/d  min={np.nanmin(a):5.2f} max={np.nanmax(a):5.2f}  "
              + " ".join(f"{v:.2f}" for v in a))

    for k, v in ex4.items():
        show(f"ex4 {k} (x500)", np.array(v) * 500)
    for k in ("ex9_cold_room_kw", "ex19_oil_palm_kw", "ex22_rice_mill_kw", "ex12_e2w_kw",
              "ex15_hammer_mill_kw", "ex15_wet_grinder_kw"):
        show(k, res[k])
    for name, d in ex23.items():
        for k, v in d.items():
            show(f"ex23 {name} {k}", v)
    for k, v in ex5.items():
        show(f"ex5 {k}", v)


if __name__ == "__main__":
    main()
