# When do productive loads lower the cost of minigrid electricity? Model, data and results

**Newest paper:** O. E. Abiodun, *Cheaper or dearer? Why studies disagree about productive loads and minigrid costs* (manuscript, 2026). Its code, data, search rules and results are in [`why-studies-disagree/`](why-studies-disagree/). Its Section 5 uses the hourly model described below (version 2.0.0). The rest of this README is about the earlier manuscripts.

Code and extracted data for the earlier paper:

> O. E. Abiodun, *When do productive loads lower the cost of minigrid electricity? Shared costs, spare capacity and scale* (manuscript, 2026).

Its tests, plan and results are in [`shared-costs/`](shared-costs/). They use the model in `model/`, which was written for an earlier manuscript, *How much do productive-use loads lower minigrid costs? A simple rule and an open verification for Nigeria* (archived as version 1.1.0). The new paper replaces that manuscript. Table, figure, equation and section numbers in the rest of this README, in `model/` and in `figures/` refer to the earlier one.

The model predicts how adding a productive-use (PUE) load — a mill, a cold room, a cassava grater — changes the levelized cost of electricity (LCOE) of a solar–battery–diesel minigrid. It uses **only inputs published in RMI's report *Harvesting Sunshine* (2024)**:

- hourly load profiles extracted directly from the report's vector charts (`sources/digitize_rmi.py`);
- costs, financing and HOMER settings from its Appendix A;
- an LCOE accounting reconstructed from its Appendix B sensitivity table (reproduces all five published values to within US$0.004/kWh).

An hourly load-following dispatch (with HOMER's default operating reserve) absorbs PUE load into otherwise-curtailed PV, and a least-cost augmentation restores 0% capacity shortage. No dispatch or cost parameter is tuned to the results used for testing; the paper's Section 3.5 lists the choices informed by them. Results are compared with HOMER outputs, not with measured costs.

## Difference from version 1.1.0

A finer search in `shared-costs/` moves three of the figures below by 0.4 to 0.5 points (rice mill −4.4%, oil palm −12.7%, cold room −18.6%). The paper uses the finer figures.

## Main results of the model on RMI's cases

| Test | RMI (HOMER) | This model | Energy-share rule (Eq. 4) |
|---|---|---|---|
| Five single-PUE cases (wet grinder, e-two-wheeler, hammer mill, rice mill, oil palm) | — | mean absolute difference 0.74 pp | 0.86 pp |
| LCOE, 200-connection system | US$0.91/kWh | US$0.904/kWh | — |
| LCOE, 1,000-connection system | US$0.45/kWh | US$0.447/kWh | — |
| Chito multi-PUE case (29 machines) | −20.5% | −20.2% | −23.4% |
| Walk-in cold room | −25% | −18% | −20.1% (limit at zero added cost) |

Conclusions hold across 24 one-at-a-time variations (`model/sensitivity.py`) and 40 joint samples (`model/uncertainty.py`) of the assumptions RMI does not publish. The energy-share rule stays within 1 pp of the hourly model for midday loads up to about 30% of community energy, and about 5% for evening loads, on the reference system.

## Repository layout

```
sources/
  digitize_rmi.py         extracts hourly profiles from the RMI report's vector charts
  rmi_profiles_raw.json   the extracted profiles (output of digitize_rmi.py)
model/
  pue_model.py            core dispatch (vectorised), PVGIS download, original placeholder model
  pue_model_rmi.py        main model on RMI inputs; --cassava runs the cassava scenarios
  validate_extended.py    200/1,000-connection systems and the Chito multi-PUE case
  benchmarks.py           benchmarks, energy-share breakdown, cold-room tests, seasonal cassava
  sensitivity.py          24-variant sensitivity analysis
  uncertainty.py          40-sample joint uncertainty analysis
  figures.py              all paper figures and the graphical abstract
  data/                   cached PVGIS hourly PV output (Ibadan, Abuja, Chito; 2019)
  results/                JSON outputs used in the paper (*_noreserve = without operating reserve)
figures/                  figures of the earlier manuscript (PNG 300 dpi + PDF)
shared-costs/             tests, plan, figures and results of the version 2 manuscript
why-studies-disagree/     rebuild of eleven published studies: code, data, search record, results
```

## Reproducing the results

Requires Python 3.10+. For the newest paper, follow [`why-studies-disagree/README.md`](why-studies-disagree/README.md). For version 2, follow the table in [`shared-costs/README.md`](shared-costs/README.md). For the earlier results:

```bash
pip install -r requirements.txt
cd model
python pue_model_rmi.py            # Tables 1–4      -> results/results_rmi_inputs.json
python pue_model_rmi.py --cassava  # Table 7         -> results/cassava_rmi_inputs.json
python validate_extended.py        # Tables 5–6      -> results/validation_extended.json
python benchmarks.py               # Tables 2, 8, Fig. 8 (~5 min) -> results/benchmarks.json
python sensitivity.py              # Fig. 7 (~10 min) -> results/sensitivity.json
python uncertainty.py              # joint test (~25 min) -> results/uncertainty.json
python figures.py                  # all figures     -> ../figures/
```

PVGIS data are cached in `model/data/`; delete them to re-download from the EU JRC PVGIS API.

To re-extract the load profiles, download the RMI report from <https://rmi.org/insight/harvesting-sunshine>, save it as `sources/RMI_Harvesting_Sunshine_2024.pdf`, then run `python digitize_rmi.py` inside `sources/`. The report itself is not redistributed here.

## Assumptions not published by RMI

Battery calendar life (15 yr), genset life (15,000 h), inverter life (10 yr), HOMER default fuel curve (0.08145 L/h/kW + 0.246 L/kWh), 0.5C battery power, 10% minimum state of charge, 25% genset minimum load, HOMER default operating reserve (10% of load + 25% of PV), PVGIS SARAH-2 2019 irradiance (RMI used NREL NSRDB), O&M unchanged when PUE is added. All are varied in `sensitivity.py`.

## Data sources

- H. A. Daggash et al., *Harvesting Sunshine: How Productive Uses of Minigrid Electricity Make Farmers Richer and Energy Cheaper*, RMI, 2024.
- S. Santana et al. (Deloitte / RMI), *Agricultural Productive Use Stimulation in Nigeria: Value Chain & Mini-Grid Feasibility Study*, USAID NPSP, 2020 (cassava grater data).
- EU JRC, PVGIS (SARAH-2), <https://re.jrc.ec.europa.eu/pvg_tools/>.

Extracted profiles are numerical readings of charts published by RMI and are provided for reproducibility; please cite the original report when using them.

## Licence

Code: MIT (see `LICENSE`). Profiles extracted from RMI's report (`sources/rmi_profiles_raw.json`): CC BY-SA 4.0, as for the report itself. If you use this work, please cite the paper (see `CITATION.cff`).
