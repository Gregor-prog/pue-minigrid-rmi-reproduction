# Shared costs, spare capacity and scale

Scripts and results for the paper *When do productive loads lower the cost of minigrid electricity? Shared costs, spare capacity and scale* (O. E. Abiodun). They import the model in `../model` without changing it.

`PLAN.md` holds the tests and pass rules, most of them written before the runs, and every later change. All result tables are in `results/`.

| Script | Gives |
|---|---|
| `t1.py` | five RMI loads, the cold room and a cassava hub, with and without spare capacity |
| `t2.py midday` (also `"late afternoon"`, `evening`, `"all day"`) | Fig. 2 |
| `t34.py` | Table 2, Fig. 3 |
| `t5b.py 0` to `3` | Table 3 |
| `t6b.py 6 disc`, `6 und`, `7 disc`, `7 und` | systems sized from nothing (6) and the 29 machines at Chito (7) |
| `t8.py YEAR SEEDS` (2015-2019; seeds `12` and `345`), then `t8_summary.py` | Table 1, Fig. 1 |
| `t9.py` | the systems of Farthing et al. (2023) rebuilt, Table 5 |
| `t10.py LOAD a` (also `b`, `c`; add `und`), LOAD = `rice_mill`, `hub`, `oil_palm`, `cold_room`, `squeeze` | seasonal loads, Table 4 |
| `t10.py grow a` (also `c`, `grow3`, `dull`) | a growing three-month load, Section 4.5 |
| `t12.py` | how much of the shared cost can follow plant size before the fall ends, Section 4.5 (uses the `t10` results) |
| `collect_numbers.py`, `make_figures.py` | numbers in the text; figures |

`nospare.py`, `t5.py`, `t67.py` and `results/t10_first_run/` are first versions, kept because `PLAN.md` refers to them. `t5check.py` explains the last row of Table 3.

Each command takes about a minute or less on a laptop. Run `t1.py` before `t34.py`.
The scripts were written and run with the help of Claude (Anthropic), an AI assistant, as stated in the paper.
