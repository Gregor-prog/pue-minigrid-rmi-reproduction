# Cheaper or dearer? Why studies disagree about productive loads and minigrid costs

Code, data and search record for the paper of this name (O. E. Abiodun, manuscript, 2026). Eleven published studies of African minigrids are rebuilt from their own numbers and written in one equation, giving 67 comparisons of the cost per kWh with and without a productive load.

## Run it

Python 3.10+ with `numpy` and `matplotlib`. Run from this folder, in this order:

| Script | What it does |
|---|---|
| `nrel_digitise.py <report.pdf>` | Reads bar heights from the charts of Booth et al. (2018) into `data/nrel.json`. Optional: the output is included, the report is not. Needs `pdftocairo`. |
| `nrel.py` | Rebuilds Booth et al. (2018) |
| `combine.py` | Puts all comparisons in one list, `results/all_cases.json`. Uses results in `../shared-costs/results/` for the RMI, Farthing and Kyriakarakos cases |
| `gelchu.py`, `ghana.py`, `jimoh.py`, `kwale_togo.py`, `madagascar.py`, `wamalwa.py` | Rebuild one study each (or two) and print the checks |
| `final_table.py`, `paper_numbers.py` | Table 1 and the counts quoted in the text |
| `main_figure.py`, `figure2.py` | Figures 1 and 2 |

Printed output of each script is kept in `results/`. In the code, `s`, `g`, `m`, `f` and `c` are the quantities of Equations (1) and (2).

## Records

- `PLAN.md`: the first idea and the results that would count against it, written before the exact values were computed. The idea failed as the main reason; Section 3.3 of the paper says so.
- `search/PROTOCOL.md`: search rules, written before the search, and what was found.
- `search/screening.csv`: decision for each of the 213 papers from the OpenAlex word search. Papers found by citation (about 380) were filtered by key words and are not listed one by one.
- `search/run.py`, `more.py`, `cited_by.py`: the search scripts.

## Limits

- Jimoh et al. (2025) do not print unit costs in the article; three coefficients are fitted. Energy in `data/jimoh_year1_MWh.json` is summed from their open load files (https://doi.org/10.5281/zenodo.14946607).
- Wamalwa (2024) does not print energy; it is worked out, and is rough for the two larger Ethiopian cases.
- Published papers and reports are not included. All are cited in the paper.

Written with the help of Claude Opus 5.6 (Anthropic); see Section 3.4 of the paper. MIT licence.
