# FloodPlan v1.0.0 engineering audit

## Decision under review

Could prediction error reverse the preferred Egg injection schedule? The surrogate's lead over its next candidate was about $125,000. Its mean absolute NPV error on the selected schedule was about $146,000. These are different statistics. The error alone cannot settle a paired ranking.

We froze the original schedule and ran every feasible single-coordinate move of 0.05 on the same 20 test models. The selected schedule is at the upper early-rate bound and both later lower bounds. That leaves three neighbors. Each multiplier scales 79.5 reservoir m³/day per injector for 24, 36 and 60 reporting periods of 30 days each. The score averages mean NPV and the mean of the lowest four NPVs within each schedule.

| Multipliers | Mean, $M | Worst fifth, $M | Score, $M | Selected beats alternative |
| --- | ---: | ---: | ---: | ---: |
| 1.20 / 0.65 / 0.65 | 87.770 | 84.012 | 85.891 | Selected |
| 1.20 / 0.70 / 0.65 | 87.621 | 83.915 | 85.768 | 20 of 20 |
| 1.20 / 0.65 / 0.70 | 87.483 | 83.767 | 85.625 | 20 of 20 |
| 1.15 / 0.65 / 0.65 | 87.483 | 83.703 | 85.593 | 20 of 20 |

The closest challenger increases middle-period injection. The selected schedule leads by $123,325 after rounding. The maximum reported balance error over the additional runs was 2.725 × 10⁻⁶ rm³ or less. The maximum pressure-equation residual was below 8.74 × 10⁻¹⁰ rm³/day. Total oil plus produced water agreed with injected volume within 3 × 10⁻⁶ rm³ in the saved endpoints.

This is a post-selection sensitivity check. The same 20 geology IDs appeared in the original evaluation. The 60 comparisons are paired and share cases. There are only 20 distinct geologies here. Simultaneous changes, finer rate increments and different economics could change the ranking. A global full-simulator optimum remains unproven.

[Run logs](https://github.com/athasfin/FloodPlan/actions/runs/53026217720) · [Neighbor endpoints](results/control/neighbors.csv) · [Locked histories](results/control/chosen.csv) · [Cost model](floodplan/opt/README.md)

Run `python -m unittest test_release test_control` to check identities, mass closure, scores and paired wins. The neighbor CSV stores endpoints and discounted NPV. Repricing the intermediate flows requires rerunning the simulation. Use the manual Egg neighborhood workflow or run `python -m floodplan.opt.neighbors 0` through index 19 with the [ensemble inputs](ensemble/README.md). Each batch writes one neighbor file under private/ensemble. Sort these by numeric ID before concatenating beneath the existing header. The expensive runs preceded the new work guards. The transport equations are unchanged.

## Failure modes and checks

| Risk | Change and verification |
| --- | --- |
| A refinement changes a decision silently | verify.py fails on a changed 350-bar classification or winner, nonfinite output, balance or flow errors ≥10⁻⁵ in their respective units, oil difference above 0.1% or peak difference above 2.5 bar. These are regression limits chosen after inspecting this suite. |
| Tiny pressure intervals or unstable transport consume excessive work | Both engines preflight time controls and bound transport work. The two-million-step budget is a software guard. It does not imply convergence. |
| Empty histories, invalid cumulative totals or nonfinite costs distort economics | Validate time ordering and totals in the planner. Require 120 finite observations in Egg cash flows. Score held-out rows explicitly to exclude unavailable runs. |
| Misleading diagnostic inputs | Reject nonfinite tank properties, decreasing Cole totals and nonpositive active Hall pressure differences under the common-datum assumption. Check gauge and datum before interpreting a rejection. |
| A user sees a different limit from the one used | Invalid values produce a preview warning and disable applying and exporting. The ranking export gives both simulators' peak pressures and classifications. Test the 350.4-bar disagreement. |
| Every plan loses money | Show a warning. A positive operating margin still excludes fixed costs, capital and taxes in the 2D planner. The Egg study has separate economics. |
| Cross-platform grid rounding | The first container run found a maximum relative permeability difference of 2.33 × 10⁻¹⁶ or less on six cells. Test CSV values and row reordering exactly. Allow 32 double-precision epsilons relative error with zero absolute tolerance for regeneration from equations. |
| Stale assets or broken deployment | Verify the committed manifest before rebuilding. Exercise Chromium on desktop and mobile, compare Pages bytes with the committed HTML, and run the local app examples in Docker. |

## Evidence boundaries

- [OPM comparison](benchmark/README.md) uses archived solver outputs. Release checks inspect these records. The external solver was not rerun for this audit. Pressure near a threshold requires finer time and space studies.
- [Volve reconciliation](floodplan/volve/README.md) checks transformations and keeps missing observations and discrepancies visible. Volve is a field-data case study. The synthetic models have no calibrated Volve rock, PVT or pressure history.
- [Uncertainty](ensemble/README.md) and [surrogate errors](floodplan/surrogate/README.md) refer to a finite synthetic ensemble. Performance on other fields is unknown.
- No fracture constraint, individual injector allocation, facility capacity, automatic shut-in or operating approval is provided. The release supports education and reproducible screening.

Check a clean checkout on Linux with `sha256sum -c MANIFEST.sha256` before regeneration. It covers reference data, criteria and the standalone dashboard. Different numerical libraries can change regenerated floating-point text. Use the engineering tolerances for regenerated cases. See the [pipeline](.github/workflows/check.yml) for the exact checks.
