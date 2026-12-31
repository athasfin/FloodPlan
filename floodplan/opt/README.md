# Control-aware waterflood optimization

[Dashboard](https://athasfin.github.io/FloodPlan/#optimization) · [All feasible schedules](../../results/control/ranking.csv) · [Evaluation](../../results/control/report.json) · [Variable-rate simulations](https://github.com/athasfin/FloodPlan/actions/runs/53023371859) · [Frozen schedule validation](https://github.com/athasfin/FloodPlan/actions/runs/53023829227)

## Decision and scope

All eight Egg injectors operate at the same rate in each period, with producers fixed at 395 bar. Each multiplier runs from 0.65 through 1.20 by 0.05. Total injected volume may not exceed the constant-rate base case of 2,289,600 rm³. These are experimental bounds. The full simulator changes rates at 30-day boundaries and accumulates actual injected volume in the material balance.

| Days | Base per injector | Selected per injector | Selected field total |
| --- | ---: | ---: | ---: |
| 1–720 | 79.5 | 95.400 | 763.2 |
| 721–1,800 | 79.5 | 51.675 | 413.4 |
| 1,801–3,600 | 79.5 | 51.675 | 413.4 |

Rates are reservoir m³/day. The last two periods independently selected the same lower limit. The winner lies at control bounds. The search establishes the best surrogate score on this grid only. The simulator independently checks that schedule against the base case. It does not exhaustively solve all candidates. The second-ranked predicted score is only $0.125M below the first. The selected policy's mean absolute NPV error on test geologies was $0.146M. Exact ranking of near ties remains uncertain.

## Economics and downside

These illustrative assumptions support a reproducible comparison. The project spends $20M upfront. End-of-period cash flow equals $300 times oil produced less $9 times water injected and $12 times water produced, all at reservoir conditions. For each 30-day interval ending at day d divide cash by 1.10 raised to d/365. NPV is the sum of these flows less initial capital. No taxes, royalties, fixed overhead, terminal value, abandonment or shut-in options are included.

The score gives 50% weight to expected NPV and 50% to the average NPV of the worst 20% of geological outcomes. Each model has equal probability. Downside means 12 cases at selection and four at testing. Each strategy has its own worst cases. The dashboard slider changes the selection weight without reusing test outcomes. The same candidate maximized both component scores, so it wins at every intermediate weight.

[Integer differential evolution](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.differential_evolution.html) with seed 606 selects three grid indices between 13 and 24. The [generation history](../../results/control/search.json) and complete enumeration agree. Unit tests independently reprice every candidate from monthly changes in oil and water.

## Training and validation

The [Week 5 split](../../results/surrogate/split.json) stays fixed. The [Egg ensemble](../../ensemble) comes from [Jansen and colleagues](https://doi.org/10.1002/gdj3.21). The reference is FloodPlan's seven-layer synthetic simulator. No new OPM or field validation is implied.

1. Generate one continuous feasible three-stage schedule for each of the 100 geologies using seed 606. Replay the Week 5 ML oil curves from reduced simulations. The single baseline curve per geology can be cached across schedule searches.
2. Interpolate that curve at the equivalent cumulative injected volume. This time shift approximates displacement under a rate change. Fit multi-output ridge regression on 60 geologies to correct monthly oil residuals with three multiplier deviations, their squares and pairwise products. Penalty 0.02, no intercept. Corrections vanish at base rates. Enforce nonnegative, nondecreasing cumulative water and oil totals that sum to injection. The controlled surrogate predicts volumes and economics. The separate Week 5 map model remains specific to its fixed schedule.
3. Rank schedules using only those 60 fitting geologies. Freeze the [chosen rates](../../results/control/chosen.txt), then recompute them with the simulator on the 20 calibration and 20 test geologies. Each group stays separate. For the 20 random test schedules, mean absolute errors were as follows.

| Predictor | Oil across dates, rm³ | Final oil, rm³ | NPV, $M |
| --- | ---: | ---: | ---: |
| Unchanged fixed-rate forecast | 18,374 | 9,072 | 4.703 |
| Injected-volume interpolation | 780 | 1,127 | 0.171 |
| Interpolation plus regression | 720 | 791 | 0.131 |

## Calibration

For each policy separately, score a calibration geology by its largest absolute error over all 120 dates and two variables. Normalize cumulative oil by 1,000 rm³ and cumulative discounted cash by $0.30M, equivalent at the assumed oil price. The nominal 90% split conformal radius is the 19th smallest of 20 scores. Multiply back by the two scales to get simultaneous half-widths. The bands describe model error conditional on a fixed policy. The [conformal prediction framework](https://arxiv.org/abs/2107.07511) relies on exchangeability.

| Policy | Oil half-width | Discounted cash half-width | Both histories covered |
| --- | ---: | ---: | ---: |
| Base | 3,001 rm³ | $0.900M | 19/20 |
| Selected | 3,577 rm³ | $1.073M | 20/20 |

Week 5's endpoint-only interval covered 14/20 with a half-width of 788 rm³. Broader bands improved observed coverage at the cost of sharpness. The base test IDs were already examined in Week 5. The controlled outcomes are new simulations on those same IDs. Results from 20 geologies do not establish universal 90% reliability. The reported bands do not cover arbitrary slider selections.

## What drives the gain?

| Full simulation on 20 held-out cases | Base | Selected |
| --- | ---: | ---: |
| Oil produced, mean rm³ | 503,620 | 489,226 |
| Water injected, rm³ | 2,289,600 | 1,740,096 |
| Mean discounted oil revenue | $128.84M | $127.65M |
| Mean discounted injection cost | $13.31M | $10.71M |
| Mean discounted disposal cost | $12.59M | $9.17M |
| Mean NPV | $82.94M | $87.77M |
| Worst-fifth mean NPV | $79.67M | $84.01M |
| Risk-adjusted NPV | $81.30M | $85.89M |

All 20 paired NPVs increased, with the smallest gain $4.13M. A paired percentile bootstrap over geologies (10,000 draws, seed 606, re-ranking each tail) gives a descriptive 95% interval of $4.42M to $4.81M for the score gain. It conditions on the chosen schedule, ensemble and economic assumptions. It excludes selection and model-form uncertainty.

The highest end-of-month injector BHP in the 40 selected-policy runs was 425.14 bar. Transient peaks can be higher. No fracture pressure or operating limit is supplied. The 2D planner's 350-bar screen is unrelated. Maximum phase residual over the 140 new runs was below 0.000006 rm³. These synthetic results are for research screening only.

## Reproduce from the repository root

After installing requirements.txt, use the committed inputs for the offline path.

~~~sh
python -m floodplan.opt.control
python -m floodplan.opt.report
python -m unittest test_control
python -c "import build; build.render()"
~~~

To start from a verified permeability file, follow the [compiler instructions](../surrogate) first. The example below predicts one schedule for model 25.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m floodplan.surrogate.proxy
python -m floodplan.opt --id 25 --multipliers 1.20 0.65 0.65 --out private/plan.csv
~~~

For fresh solver runs, rebuild the Week 5 proxy files locally and run python -m floodplan.opt.prepare baseline private/ml. Use Actions → Control simulations for each mode, or run the following in Bash. The chosen mode must use the frozen schedule. If changing it, regenerate the chosen runs before reporting. Workflow artifacts contain text files that can be unpacked and supplied to prepare in place of private/ensemble.

~~~sh
for i in {0..19}; do python -m floodplan.opt.experiment random "$i"; done
python -m floodplan.opt.prepare random private/ensemble
python -m floodplan.opt.control
for i in {0..19}; do python -m floodplan.opt.experiment chosen "$i"; done
python -m floodplan.opt.prepare chosen private/ensemble
python -m floodplan.opt.report
~~~
