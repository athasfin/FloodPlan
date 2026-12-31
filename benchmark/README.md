# FloodPlan 0.4 · External simulator comparison

[Interactive validation](https://athasfin.github.io/FloodPlan/#validation) · [OPM execution](https://github.com/athasfin/FloodPlan/actions/runs/52941335260) · [Paired outputs](../results/validation) · [All scores](../results/validation/scores.json)

Two comparisons answer separate questions. The first tests a new three-dimensional extension on one reconstructed Egg case. The second tests the original two-dimensional planning geometry on every candidate offered by the dashboard. OPM Flow 2026.10 supplied independent reference solutions for both. These are synthetic benchmarks. Neither test establishes field accuracy or covers the entire geological ensemble.

![Egg oil-rate comparison and pressure residuals for all planning cases](../results/validation/comparison.png)

## What changed in the planner

An initial [three-plan run](https://github.com/athasfin/FloodPlan/actions/runs/52940978794) exposed a pressure-screen disagreement. At 400 m³/day with 60% north, version 0.3.1 predicted 346.73 bar and OPM gave 350.60 bar. That discrepancy was smaller than the 5-bar tolerance, yet it reversed the decision at 350 bar. This is why the pressure classification has its own separate test.

The old pressure operator averaged the products of directional rock permeability and total mobility harmonically. The revised operator harmonically combines the rock terms, selects the upstream total mobility and resolves pressure if a face changes direction. The flux test reconstructs this relation directly. The old path remains available with legacy=True for regression only. The pressure limit, plan grid, rock maps, fluid and economic settings did not change.

| 2D case | Earlier peak | Revised peak | OPM peak | Revised screen |
| --- | ---: | ---: | ---: | --- |
| 300 m³/day, 50% north | 325.30 | 328.66 | 328.84 | Pass |
| 400 m³/day, 50% north | 366.95 | 371.48 | 371.80 | Over |
| 400 m³/day, 60% north | 346.73 | 350.24 | 350.60 | Over |

Pressures are in bar. The [original three histories](../results/validation/initial_three.csv) preserve the discrepancy. These three cases informed development. The remaining 32 combinations were added after the fix. All plans share one grid, so they cannot establish geological generalization.

### Full planning sweep

Each case pairs 36 month-end records over 1,080 days. Both simulators classify 15 plans as feasible and 20 as over the illustrative 350-bar threshold. Applying the same discounted operating-margin calculation to each simulator's volumes selects 300 m³/day with 40% north. Its peak is 344.53 bar in FloodPlan and 344.84 bar in OPM. Margins are USD 49.53 million and USD 49.45 million respectively. The next-best feasible alternative by OPM margin is 500 m³/day with 80% north.

| Measure across 35 plans | Worst difference | Project limit |
| --- | ---: | ---: |
| Final cumulative oil | 0.163% | 5% |
| Final cumulative water | 0.559% | 5% |
| Cumulative water injection | 0% | 0.5% |
| Peak injector-cell pressure | 3.4852 bar | 5 bar |
| Interval oil-rate RMSE / total injection rate | 0.362% | 5% |
| First interval over 1% water cut | 30 days | 60 days |
| Pressure classification | 0 disagreements | 0 disagreements |

The OPM deck generator copies the 2D grid and controls, tabulates the Corey functions at 121 saturations, sets fluid compressibility to 10⁻⁹/bar and uses a large finite connection factor of 100,000 in metric deck units to approximate fixed-pressure production cells. Both injector block pressures are sampled every half day for 30 days and daily thereafter. OPM uses a fully implicit solution with adaptive internal steps. FloodPlan samples the maximum cell pressure at its pressure solves. With only positive sources and fixed sinks on this closed grid, a maximum occurs at an injector. Neither quantity is an injector wellbore pressure.

The largest remaining peak discrepancy occurs at 500 m³/day with 20% north. The chart shows a tendency to underpredict peaks, particularly for high-pressure cases. Sampling intervals, face mobility, implicit versus explicit transport and finite well conductance differ. No single cause is established for the remaining differences. Editing the screen can reverse a decision, for example at 350.4 bar for the former winner. The dashboard flags a disagreement for the selected plan. The editable ranking uses FloodPlan pressures.

## Egg · Seven-layer cross-check

The source is the [Egg Model dataset](https://doi.org/10.4121/uuid:916c86cd-3558-4672-829a-105c62985ab2) described by [Jansen et al. (2014)](https://doi.org/10.1002/gdj3.21). Input arrays come from [Equinor's pinned FlowNet test archive](https://github.com/equinor/flownet-testdata/tree/30d01907f0f8fea4483a12f7a3a2b499a2ea2330/egg/input_model). The [FlowNet documentation](https://github.com/equinor/flownet/blob/ef258c44e1332eab5336d09bc351914d642d56fc/docs/egg_model_example.rst) describes its modified completion intervals. We explicitly restore completions to layers 1–7 for all twelve wells and request field pressure. This reconstruction uses the archived SWOF table and schedule. The table contains rounded values and an oil-mobility endpoint at Sw = 0.85. Use the input deck for replication, as a fit to textbook Corey exponents can differ. The run represents one case from the Egg family. No claim of byte identity with a 4TU deck is made.

The 60 × 60 × 7 grid has 18,553 active cells, 52,113 interior connections and a pore volume of 949,913.6 m³. Each cell measures 8 × 8 × 4 m. Porosity is 20%, Ky equals Kx and Kz equals 0.1 Kx. Initial water saturation is 0.10, with immobile water through 0.20. Oil and water viscosities are 5 and 1 cP. Each injector supplies 79.5 m³/day, or 636 m³/day total. Four producers are held at 395 bar. At all report times the 420-bar OPM injector limit was nonbinding. The comparison uses 120 reports spaced 30 days apart.

FloodPlan treats both phases as incompressible. It solves a sparse pressure equation on the active grid, adding one pressure unknown per injector for completion allocation. Vertical completions use a Peaceman index with radius 0.10 m and effective radius 0.14 times the cell diagonal in plan view. The pressure variable removes the oil hydrostatic head. The water potential includes the density difference. The model uses harmonic total mobility for this separate 3D pressure operator, upstream fractional flow for viscous transport and a gravity segregation term with water mobility above and oil mobility below. The produced-fluid well head correction uses a mobility-weighted water fraction. Crossflow causes a stop. Unlike the 2D planner, this module has vertical connections and well indices.

OPM initializes by equilibrium at 400 bar at 4,000 m and uses slightly compressible oil and water (10⁻⁵/bar). The incompressible solution has no independent pressure initialization. Reported mean pressure is a pore-volume average over the active cells. The comparison uses OPM FPR and phase summary volumes at surface conditions against FloodPlan reservoir volumes with unit volume factors. These small model differences remain in the residuals.

| Metric | Reference time steps | Finer time steps | Limit |
| --- | ---: | ---: | ---: |
| Final oil error | 0.410% | 0.396% | 5% |
| Final water error | 0.114% | 0.110% | 5% |
| Oil-rate RMSE / 636 | 0.595% | 0.603% | 5% |
| Water-rate RMSE / 636 | 0.599% | 0.607% | 5% |
| Injection error | 0% | 0% | 0.5% |
| Field pressure MAE | 0.171 bar | 0.175 bar | 1 bar |
| Injector BHP MAE | 0.095 bar | 0.098 bar | 2 bar |
| Worst producer oil-rate RMSE / own OPM peak | 1.494% | 1.522% | 15% |
| First interval above 1% water cut | Day 180 in both | Day 180 in both | 60 days difference |

At day 3,600 the reference FloodPlan run produced 498,512 m³ of oil and OPM produced 496,476 m³. Maximum phase residuals at report times were 1.79 × 10⁻⁶ m³ or less for the reference run and 2.67 × 10⁻⁶ m³ or less for the finer run. Local flow residuals remained below 10⁻⁹ m³/day. These checks measure conservation within FloodPlan. They do not measure agreement with OPM.

Both FloodPlan runs update pressure daily for the first month. Subsequent updates are every ten days with a transport safety factor of 0.78, then every five days with factor 0.50 for the finer study. Some rate errors increase slightly on refinement. This is a sensitivity check, with no claim of monotonic or spatial convergence.

### Scoring and provenance

Relative volume errors use the absolute difference divided by OPM's final value. MAE is the mean absolute error. RMSE is the square root of the mean squared difference. Egg rate comparisons use report-time rates. Planning rate comparisons use differences in cumulative volumes over 30 days. Breakthrough is the first interval whose produced water volume exceeds 1% of produced liquid volume. End dates can mask timing differences within a month. Pressure and volume histories are compared at matching dates with no fitted correction or interpolation.

Project thresholds were recorded in the [Egg comparison commit](https://github.com/athasfin/FloodPlan/commit/b51b4c7ba19e35f9b5b492626646675f04a94a0d) and [planning comparison commit](https://github.com/athasfin/FloodPlan/commit/22c5cb77f542d1b75ffc62d1791917dd12af1f89). These are engineering screening tolerances chosen for this project. Successful development checks are not a blind prediction experiment.

- [OPM reference run and original field results](https://github.com/athasfin/FloodPlan/actions/runs/52940449447)
- [Complete 35-plan reference run](https://github.com/athasfin/FloodPlan/actions/runs/52941335260)
- [Reference input checks](source.py), [deck generator](planning.py), [3D solver](../floodplan/sim/egg.py) and [score definitions](score.py)
- [Raw paired histories and machine-readable results](../results/validation)

### Reproduction

To audit the bundled histories on any supported Python platform, run the following from the repository root after installing requirements.txt.

~~~sh
python -m benchmark.score
python -m unittest discover -v
python -m benchmark.figure
~~~

To rerun the external reference, use the manual **Egg benchmark** workflow or install [OPM Flow](https://opm-project.org/?page_id=245) and resdata 7.0.2 on Linux. The recorded runs used Flow 2026.10. The Ubuntu package archive can change, so compare the printed version before interpreting differences. Use a clean checkout. The final step replaces the validation CSVs. Keep third-party inputs under the ignored private directory. The repository contains code and derived results, with upstream terms applying to downloaded inputs.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pip install -r requirements.txt resdata==7.0.2
flow --version
python benchmark/source.py
python -m benchmark.planning
(cd private/egg && flow STANDARD.DATA && python ../../benchmark/summary.py STANDARD)
python -m benchmark.assemble
python -m benchmark.figure
python build.py
python -m unittest discover -v
~~~
