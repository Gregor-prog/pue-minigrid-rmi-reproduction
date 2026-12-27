from core import *
y = int(sys.argv[1]); out = []
for sd in map(int, sys.argv[2]):
    cs = Case(sd, y)
    for n, s, k in (("rice_mill", cs.pue["rice_mill"], 6.2), ("oil_palm", cs.pue["oil_palm"], 20.), ("cold_room", cs.pue["cold_room"], 34.), ("grating hub", shape(WIN["midday"], 17.5), 17.5)):
        ld = M.with_variability(s, 100 + sd); out.append(dict(year=y, seed=sd, load=n, spare=change(spare(cs, ld, k)["add"], k), none=change(none(cs, ld, k)["add"], k)))
save(f"t8_{y}_{sys.argv[2]}", out); print(y, "done")
