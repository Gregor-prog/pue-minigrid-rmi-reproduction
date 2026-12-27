# Test plan for the new version (written 26 Dec 2026, before running)
Question: **why do productive loads lower a minigrid's cost per kWh, and when do they not?**
Three possible reasons: (1) the same lines, connections and staff are shared over more kWh; (2) spare generating capacity is used; (3) a bigger system is cheaper per unit (scale).
The trial (`nospare.py`) was seen before this plan, so T1 is a check of it, not a blind test. T2-T8 have not been run.

## Accounting (an identity, not a finding)
s = added energy / existing energy; g = generation's share of lifetime cost; m = generation cost per added kWh / average generation cost per existing kWh; f = growth of the other costs, as a share of growth in energy (0 = no growth, 1 = in step).
change in LCOE = s/(1+s) x [ g m + (1-g) f - 1 ]
The old rule is m = 0, f = 0. The editor's case (no fall) needs g m + (1-g) f = 1, for example m = 1 and f = 1, or g = 1 and m = 1.

## Three capacity cases for every load
free: added cost 0. spare: load joins the reference system, which is enlarged only if needed (submitted paper's case). none: load gets its own least-cost PV, battery and genset, nothing from the existing plant.

## Tests
- T1 Six RMI loads and the 5 t/day grating hub, three cases. Search in two steps (coarse, then finer around the best). Choice by discounted cost (as submitted) and by undiscounted cost.
  Rule: with the same yardstick for choosing and reporting, "spare" must not cost more than "none" by more than 2% of the added cost. If it does, the search is wrong and is fixed first.
  Also: do the submitted paper's figures (six loads) move by more than 0.3 points with the finer search?
- T2 5, 10, 20, 40, 80, 135 kWh/day x midday, late afternoon, evening, all day; spare and none. Report m and the change.
- T3 f from 0 to 1; the f at which the fall disappears, for each T2 load at 40 kWh/day. Also the largest extra line/connection cost (US$) each RMI load can carry before the benefit is gone.
- T4 Scale: split RMI's published 200/500/1,000-connection costs into generation and the rest; fixed part and part per connection; f implied when energy grows by adding households instead of machines.
- T5 Other cost structures, no-spare case: O&M not escalating; ordinary discounted LCOE at 8% and at RMI's real rate; PV and battery prices x2 and x3; unexplained US$21,077 counted as generation. Report g and the change for 40 kWh/day midday and evening.
- T6 Whole system sized from nothing, with and without each load (no inherited surplus by accident of the reference design).
- T7 Chito's machines with no spare capacity.
- T8 Spread: five load seeds x five solar years for the main numbers (T1 loads).

## What would change the story
If "none" removes more than a third of the fall for daytime loads, spare capacity is a main reason and the paper says so. If g above about 0.5 is common in published cost data, the result is special to RMI's accounting and the paper says so. Everything is reported, including failures.

## Changes made while running (26 Dec)
- T1: the submitted paper's search was coarse. The finer search lowers added cost: rice mill -4.06 to -4.43, oil palm -12.28 to -12.68, cold room -18.02 to -18.55. Over the 0.3-point limit, so the new paper uses the finer numbers.
- T6/T7 first runs were noisy or mixed two yardsticks (design chosen by discounted cost, reported undiscounted, as RMI does). Redone in `t6b.py` with several starts and both yardsticks. First results kept in results/t6.json, t7.json.
- T5 first version (`t5.py`) kept RMI's design while prices changed, and mixed yardsticks. Replaced by `t5b.py`: base system sized again for each set of prices, one yardstick for choosing and reporting. First results kept.

## T9, added 26 Dec after reading Farthing et al. (2023), before computing
They find almost no change in LCOE when farm loads are added (Zambia 1.21 to 1.22, Kenya 0.83 to 0.84), and -2% to -4% when the peak is not raised. Their costs outside generation are set per kW of peak load (set-up $1,000/kW, labour $400/kW a year).
Test: rebuild their LCOE from the medians in Table 5 and prices in Table 10. Usable only if the rebuilt community-only LCOE is within 10% of theirs for that country. Then hold set-up and labour cost at the community-only level.
Prediction: as published, about 0%; with those costs held fixed, a clear fall. If the fall does not appear, the explanation is wrong and is not used.

## Prior work added 26 Dec (after the draft)
Wassie & Ahlgren 2023 read in full: overloaded system, generation costs only, productive growth gives lowest LCOE; they call it economy of scale and do not separate reasons. Our sentence that a full system sees no fall when generation is nearly the whole cost was too strong (true only if m >= 1); corrected in Section 4.2.

## T10, seasonal loads. Added 26 Dec after reading Raji et al. (2024), before computing
Raji et al. say loads lower the LCOE most when they run in the daytime and all year, and that for irrigation (Wamalwa et al.) the LCOE falls at first and then rises as the seasonal load gets larger. Our tests used loads that run all year.
Runs: rice mill, cassava hub, oil palm, cold room, same energy per working day, working 3, 6, 9 or 12 months in a row; the season is placed in the sunniest and in the least sunny run of months for Abuja 2019; spare and no spare; other costs fixed.
Also: a midday load of the same yearly energy (40 kWh/day average) squeezed into 12, 9, 6, 3 months, so that only seasonality changes. Also: a 3-month midday load grown from 20 to 640 kWh per working day, to see whether the LCOE turns up again, at RMI prices and with PV and battery prices tripled.
The 12-month runs must match the earlier results within 0.3 points, or the script is wrong.
Prediction from Eq. (1): new plant used N months costs up to 12/N times more per kWh (less where diesel is chosen). With g = 0.13 the fall gets smaller but does not vanish; where g is large it can vanish or turn into a rise.
Rule: if a 3-month load without spare capacity keeps less than two thirds of the limit, the paper must say that its main result holds for year-round loads and that spare capacity matters for seasonal ones. In the abstract, too.

## T11, Kyriakarakos et al. (2020), Rwanda. Added 26 Dec AFTER computing it (not a blind check)
Tables 6-8, Case 1.1 (households) to 2.1 (with mill): non-generation capital the same (EUR 33,500), energy from LCOE and net present cost 2,546 to 4,550 kWh/yr, limit -44.0%, published -42.8%. The 57% that Raji et al. give for this paper is not in it.
- T10 first run (26 Dec): 12-month runs match. The two-thirds rule is met (rice mill, cold room and hub fall below it in 3-month seasons), so the paper must qualify its main result. Two problems: the tripled-price run stopped at 640 kWh because the search range was too small; and designs were chosen by discounted cost and reported undiscounted, which can favour diesel in short seasons. Added: every case also with undiscounted cost for both (as in T1), and the tripled-price growth run in the least sunny season too, with a wider range. Both yardsticks are reported.
- T10 result: part of the fall kept without spare capacity (no spare / spare) 75-97% for seasons of 6 months or more, 37-82% for 3 months (50-70% with undiscounted cost for both). Against the limit: 38-87% (62-87%). No rise in LCOE found up to 640 kWh per working day. Paper changed: abstract, 4.5 (new), 5.1, 5.2, 5.3, conclusions.

## T12, shared costs tied to plant size. Added 26 Dec after reading Wamalwa et al. (2025) and re-reading Booth et al. (2018); arithmetic on T10 results, not a blind test
Both report rises in LCOE for seasonal loads (up to 22% and 7%) and both price some non-generation cost per kW of plant. Question: if a share X of the other costs grows in proportion to PV + genset kW, at what X does the fall end, for 12 and 3 months, no spare capacity?
From Eq. (1): X = [(1 - g m)/(1 - g)] / [(added kW / existing kW) / s]. If X is similar for 12 and 3 months, this explanation is wrong and is not used.
- T12 result: 53-99% of the other costs would have to follow plant size for the fall to end when loads run all year, 11-31% for 3-month loads (57-81% and 9-40% with undiscounted cost for both). Used in 4.5 and 4.6 as an explanation consistent with, not proved by, those two studies.
