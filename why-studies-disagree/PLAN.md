# Rebuild of published studies (written 30 Dec 2026, before the exact chart values were computed)
Question: **why do studies disagree about whether productive loads lower a minigrid's cost per kWh?**
Idea to test: they disagree mainly because of how each model prices the costs OUTSIDE generation (lines, set-up, staff): held fixed, or charged per kW, per customer or per site. In Eq. (1) this is f.

change in LCOE = [ s (g m + (1-g) f - 1) ] / (1+s)

Not blind: a quick trial on NREL (Booth et al. 2018), Farthing (T9) and Kyriakarakos (T11) was seen before. The trial read charts by eye and used a 10% discount rate; Table A4-1 says 15%. It is replaced here.

Rules
- A study is used only if its own with/without LCOE can be rebuilt from its own published numbers: every level within 10%, every NREL level within 5%.
- What each cost is tied to is taken from the study's text. Where the text is silent it is inferred from the sizes and costs, and called an inference.
- Counterfactual: hold the non-generation costs at the no-load level. Nothing else is changed. This is arithmetic on their design, not a new optimisation.
- The idea is WRONG if (a) f does not separate the cases that rise from the cases that fall better than m or g does, or (b) holding f = 0 does not turn most rises into falls.
- Everything is reported, including studies that cannot be rebuilt and cases that stay a rise.
