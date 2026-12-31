# [FloodPlan](https://athasfin.github.io/FloodPlan/)

**Integrated reservoir simulation, material balance and waterflood screening**  
Version 1.0.0 · Undergraduate research prototype · Volve observations and synthetic simulations

**[Open the live dashboard →](https://athasfin.github.io/FloodPlan/)** &nbsp; No download or sign-in required.

[![Engineering checks](https://github.com/athasfin/FloodPlan/actions/workflows/check.yml/badge.svg)](https://github.com/athasfin/FloodPlan/actions/workflows/check.yml)
[Download the project](https://github.com/athasfin/FloodPlan/archive/refs/heads/main.zip) · [Simulation code](floodplan/sim) · [Verification results](#verification-results)

How much water should each injector receive when reservoir pressure limits the total rate? FloodPlan compares 35 fixed injection strategies using a two-phase finite-volume simulator. Each plan includes pressure and saturation maps, production histories, a material balance check and a discounted operating margin.

[![Synthetic waterflood with permeability and porosity maps, final saturation and oil production](FloodPlan_preview.png)](https://athasfin.github.io/FloodPlan/)

## Start here

| Task | Open | What to check |
| --- | --- | --- |
| Choose an injection plan | [2D planner](https://athasfin.github.io/FloodPlan/#planner) | Apply the best feasible split at 350 bar. Export both simulators’ decisions. |
| Examine economic risk | [Egg optimization](https://athasfin.github.io/FloodPlan/#optimization) | Inspect the $123,325 lead over the nearest tested alternative. |
| Investigate field measurements | [Volve history](https://athasfin.github.io/FloodPlan/#volve) | Compare the daily and monthly records and review the allocation gaps. |
| Reproduce the work | [Installation](#run-python-locally) · [Audit](AUDIT.md) · [Releases](https://github.com/athasfin/FloodPlan/releases) | Check the reference files before rebuilding. |

**v1.0.0 scope** · Synthetic engineering screening and field-data diagnostics. The 2D planner, 3D Egg study and Volve observations use separate inputs. This release provides no field operating recommendation.

## Volve field performance

[Explore Volve](https://athasfin.github.io/FloodPlan/#volve) · [Review the source audit](floodplan/volve) · [Downloadable field records](results/volve)

What changed when F-5 switched from water injection to oil production? Select April 2016 in the dashboard to examine the transition. Compare well contributions, water cut and production reported by two sources over 104 months.

[![Monthly Volve production, injection and water cut](results/volve/history.png)](https://athasfin.github.io/FloodPlan/#volve)

The importer checks 15,634 daily well records against the monthly workbook. Oil differs by −0.32% from the Norwegian Offshore Directorate’s gross wellbore total. The dashboard retains the discrepancy and flags missing injection volumes. In 65 one-month tests, ridge regression improved injection forecast error by 14.5% over persistence. Repeating the previous rate performed better for oil and produced water.

Data from [Equinor and the Volve licence partners](https://www.equinor.com/energy/volve-data-sharing), transformed under the Equinor Open Data Licence, with gross production from the [Norwegian Offshore Directorate](https://factpages.sodir.no/en/field/PageView/All/3420717). The Volve study evaluates recorded performance. The optimization below remains a separate synthetic experiment.

## Risk-adjusted waterflood optimization

[Explore the optimizer](https://athasfin.github.io/FloodPlan/#optimization) · [Reproduce the experiment](floodplan/opt) · [Inspect all 1,291 schedules](results/control/ranking.csv) · [See the full-simulator checks](https://github.com/athasfin/FloodPlan/actions/runs/53023829227)

**Producing less oil increased project value in this synthetic case.** Across 20 held-out Egg geologies, reducing late water injection saved more in injection and disposal costs than the lost oil revenue. Risk-adjusted NPV rose by **$4.59 million (5.64%)**. The score equally weights mean NPV and the average of the lowest fifth of outcomes.

| Full-simulator results | Constant rate | Selected schedule |
| --- | ---: | ---: |
| Injection per well, days 1–720 | 79.5 rm³/day | 95.4 rm³/day |
| Injection per well, days 721–3,600 | 79.5 rm³/day | 51.675 rm³/day |
| Average oil produced | 503,620 rm³ | 489,226 rm³ |
| Mean NPV | $82.94M | $87.77M |
| Risk-adjusted NPV | $81.30M | $85.89M |

Differential evolution and exhaustive scoring selected the same three-period schedule on 60 training geologies. The last two rates coincided. A separate 20-case calibration group set joint oil and cash-flow error bands. These covered 19/20 base histories and 20/20 selected histories in the test group. The wider bands trade precision for coverage.

This is an open-loop screening study with illustrative economics and common injector rates. The simulator verified the winning candidate against the base case. The [60 additional simulations](AUDIT.md) confirmed the ranking against all three nearest individual rate changes on the same 20 test geologies. Pressure safety and field performance remain unverified.

## Machine learning surrogate

[Compare the simulator and surrogate](https://athasfin.github.io/FloodPlan/#surrogate) · [Run and reproduce the model](floodplan/surrogate) · [Inspect held-out predictions](results/surrogate/holdout.csv) · [Review the timings](https://github.com/athasfin/FloodPlan/actions/runs/53022119591)

How much accuracy do we gain by learning the errors of a simpler flow model? FloodPlan now predicts oil and water production, pressure and water saturation from Egg permeability under a fixed injection schedule. Sixty realizations were used for fitting, 20 for calibration and 20 for testing. Each geology stayed in a single group.

| Held-out result | Reduced flow model | With ML correction |
| --- | ---: | ---: |
| Final oil mean absolute percentage error | 0.281% | **0.113%** |
| Mean pressure absolute error | 0.285 bar | **0.076 bar** |
| Water breakthrough mean absolute error | 45 days | **18 days** |
| Cell saturation mean absolute error | 1.83 percentage points | **1.36 percentage points** |

The hybrid ran **19.4× faster** than the full solver by median paired speedup on three test cases. The nominal 90% endpoint interval covered **14 of 20** test cases. Treat it as experimental. The validation uses synthetic FloodPlan simulations and one operating schedule.

[![Saturation maps for Egg 25 and held-out oil predictions](results/surrogate/validation.png)](https://athasfin.github.io/FloodPlan/#surrogate)

Try **Egg 25** on the dashboard. Compare water saturation at day 900, then switch to day 3,600 to inspect the largest final oil error in the test set. Every case includes full-simulator, reduced-physics and ML forecasts.

## Geological uncertainty

[Explore the uncertainty dashboard](https://athasfin.github.io/FloodPlan/#uncertainty) · [Read the methods](ensemble/README.md) · [Inspect the forecasts](results/ensemble/forecast.csv) · [Check the full simulation run](https://github.com/athasfin/FloodPlan/actions/runs/53018847974)

**Would the waterflood produce 500,000 reservoir m³ of oil by day 3,600?** In 72 of the 100 synthetic Egg realizations it did. The wells and injection schedule stayed fixed. Changing the channel permeability altered both the amount and timing of production.

| Cumulative oil, rm³ | P90 low | P50 median | P10 high |
| --- | ---: | ---: | ---: |
| Day 900 | 374,221 | 394,519 | 408,411 |
| Day 3,600 | 495,038 | 503,235 | 508,208 |

[![Forecast band and the changing spread of cumulative oil](results/ensemble/oil.png)](https://athasfin.github.io/FloodPlan/#uncertainty)

Move the time slider, overlay an individual case and change the production target. Switch between all 100 simulations and 50,000 Monte Carlo draws from their complete histories. The latter checks sampling accuracy. The 100 simulations determine the geological information available. The seven-layer Egg experiment is separate from the 35 strategies on the 2D planning grid.

## External comparison

[Explore paired histories](https://athasfin.github.io/FloodPlan/#validation) · [Read the benchmark report](benchmark/README.md) · [Inspect the data](results/validation)

A seven-layer extension ran one reconstruction of the Egg benchmark for 3,600 days. FloodPlan produced 498,512 m³ of oil versus 496,476 m³ in OPM Flow, a 0.41% difference. Both first exceeded 1% field water cut in the interval ending on day 180. The mean absolute field-pressure difference was 0.17 bar. These results cover one synthetic realization.

The dashboard's 2D planner has a separate OPM check. It exposed a pressure discrepancy that changed the selected plan. Both simulators agree on all 35 decisions at 350 bar. The comparison panel lets you inspect the reported values, tolerances and history of each run.

[![Egg oil rates and plan pressure residuals](results/validation/comparison.png)](https://athasfin.github.io/FloodPlan/#validation)

## Try a pressure-constrained waterflood

1. [Launch FloodPlan](https://athasfin.github.io/FloodPlan/). Set injection to **400 m³/day** and the pressure limit at **350 bar**.
2. Change the north/south split to **60% / 40%**. The peak pressure rises above the limit. Select **Apply best feasible plan** to return to **300 m³/day, 40% / 60%**.
3. Press **Play** to watch the water move through the grid. Switch between pressure, saturation, Kx, Ky, Ky/Kx, porosity and cell pore volume. The map and material balance follow the slider. Summary cards and rankings describe the full run.
4. Try a different water disposal cost under **Economic assumptions** and select **Export ranking** to save a CSV. Open **Diagnostics** to explore nine classical plots.

The 2D planner uses 35 precomputed simulations. Changing the economics recalculates discounted margins immediately. The local Python app supports custom rock grids and new simulations.

For offline use, download the project ZIP, extract it and open **FloodPlan.html** in a browser.

## Which injection split passes the pressure screen?

At 400 m³/day with 60% sent north, the previous estimate of 346.73 bar was too low. OPM Flow gave 350.60 bar. Using upstream fluid mobility brings FloodPlan to 350.24 bar. Both values exceed the 350-bar example limit. The earlier selection is superseded.

| Day 1,080 | Base | Highest margin among 15 feasible plans |
| --- | ---: | ---: |
| Total injection, rm³/day | 300 | 300 |
| North share | 50% | 40% |
| Oil produced, rm³ | 193,038 | 196,639 |
| Water produced, rm³ | 130,962 | 127,361 |
| Recovery | 51.07% | 52.02% |
| Peak cell pressure, bar | 328.66 | 344.53 |
| Discounted operating margin, USD million | 48.49 | 49.53 |

Shifting 30 rm³/day south increases production by about 3,601 rm³ of oil and reduces water production by the same volume. The calculated margin increases by about USD 1.04 million. These values depend on the illustrative economics. Cell pressure provides a screening criterion only. No fracture or operating safety limit has been estimated.

### Separate the effects of permeability and storage

In **What changes with the rock?**, select 400 m³/day. The four runs below use the same 50/50 split and total pore volume. The reference Kx is unchanged. In the isotropic runs Ky equals Kx. The porosity experiment redistributes storage while keeping its total fixed.

| Permeability | Porosity | Peak bar | Oil, rm³ | First 30-day report above 1% water cut |
| --- | --- | ---: | ---: | ---: |
| Isotropic | Uniform | 343.32 | 204,881 | Day 210 |
| Isotropic | Variable | 343.31 | 210,278 | Day 240 |
| Directional | Uniform | 371.48 | 204,296 | Day 210 |
| Directional | Variable | 371.48 | 209,524 | Day 240 |

Here, decreasing Ky raises peak pressure by about 28 bar at either porosity setting. Moving more storage into the channel delays the first report over 1% water cut by one reporting interval. This is a result for these prescribed rock maps. An observed field could behave differently. See [factorial runs](results/sensitivity.csv) and [plan results](results/plans.csv).

## Run Python locally

In Windows Explorer, open the **extracted folder containing build.py**. Type powershell in its address bar. Run each line in order. Python 3.12 is recommended. Each project uses its own environment.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r web.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

For the numerical engine alone, install requirements.txt and use the standard-library test runner. In the following examples python refers to the project interpreter. Windows users can substitute .\.venv\Scripts\python.exe.

~~~sh
python -m pip install -r requirements.txt
python -B build.py
python -B -m unittest discover -v
python -B verify.py
python -B preview.py
node check_ui.js
~~~

Node is only needed for the dashboard logic test. The separate Chromium test checks playback, mobile and desktop layout, changing the pressure limit and the downloaded ranking. To reproduce it locally, run the following in the same environment.

~~~sh
python -m pip install "playwright>=1.49,<2"
python -m playwright install chromium
python check_browser.py
python check_browser.py --live
~~~

Rebuilding replaces generated tables and the HTML in the project folder. The supplied samples are synthetic. Running examples.py regenerates the oil, gas and well examples. Keep user data separately. The optional local Streamlit app accepts per-module CSVs with the exact sample headers. It does not commit uploaded records to the repository. Do not publish confidential data.

Optional Docker launch from this folder uses the same Streamlit entry point.

~~~sh
docker build -t floodplan:1.0.0 .
docker run --rm -p 127.0.0.1:8501:8501 floodplan:1.0.0
~~~

Open http://localhost:8501. The repository supplies a CI configuration for GitHub Actions. The static HTML also runs without a server.

## Run your own rock grid

1. Copy [samples/rock.csv](samples/rock.csv) to a private location. Keep the header exactly as supplied. Use one row per cell, coordinates starting at 1, permeability in mD, and porosity as a fraction. The loader rejects incomplete grids, repeated cells, transposed array shapes, invalid coordinates, nonpositive permeability and porosity outside (0,1).
2. Open **Custom grid** in the local Streamlit app, or use the command below. The example runs the selected 40/60 plan. Supply a new output directory on each run. The command leaves the offline planning dashboard unchanged.
3. Inspect history.csv, final_grid.csv and summary.csv. The private/ directory is ignored by Git and Docker. Keep all confidential inputs outside the tracked samples and results directories.

~~~sh
python -B run_case.py --grid samples/rock.csv --rate 300 --north 0.40 --out private/run1
~~~

~~~python
from floodplan.sim import Plan, RockGrid, simulate

rock = RockGrid.from_csv("samples/rock.csv")
rows = simulate(Plan(300, 0.40), rock=rock)
print(rows[-1]["peak"], rows[-1]["rf"])
~~~

The grid constructor also accepts scalars, flat 315-element arrays or 15 × 21 matrices for each of kx, ky and phi. The old k argument selects isotropic permeability and uniform 20% porosity. To repeat the v0.2 time controls, set startup=10 and legacy=True as well. Running build.py regenerates the synthetic rock template and reference results.

## How the modules connect

1. **floodplan/mbe** estimates oil inventory and support fractions from pressure, PVT and production histories. The historical tank, dry gas and monitoring examples test three different problems. They are not observations from the incompressible 2D case.
2. **floodplan/sim** supplies a common Corey fluid to both an analytical 1D displacement calculation and a 2D finite-volume model. The 2D pressure solve feeds conservative water transport. Each plan yields pressures, saturations, phase volumes and errors.
3. **floodplan/opt** evaluates discounted operating cash flows. build.py enumerates rates and splits and packages simulator histories and phase1.py cross-plots. The browser repeats the pricing and constraint logic for interactive edits.
4. **ensemble** runs [seven-layer Egg simulations](floodplan/sim/egg.py), checks material balance, estimates pointwise exceedance forecasts and exports monthly histories.
5. **floodplan/surrogate** combines a reduced pressure and transport model with fitted corrections for monthly production curves and four spatial snapshots. [Prediction and training guide](floodplan/surrogate).

## Phase 1 equations and sample schema

Use days, absolute bar, standard m³ (Sm³), reservoir m³ (rm³) and consistent volume ratios. The first observation is time zero. In the examples, pressure and PVT are synthetic averages at each survey. Providing wellhead or flowing pressure in place of average reservoir pressure invalidates a tank interpretation.

### Oil material balance

samples/oil.csv includes day, p, bo, bg, rs, bw, np_o, gp, wp, wi, gi and we. Lowercase bo, bg and bw denote current formation volume factors in rm³/Sm³. rs is solution gas per surface oil. np_o, gp and wp are cumulative surface oil, gas and water production. wi and gi are cumulative surface water and gas injection. we is cumulative influx already expressed in rm³. Index i denotes the initial state. We assume an equilibrated tank with appropriate representative properties for injected fluids.

~~~text
F_gross = Np Bo + (Gp − Np Rs) Bg + Wp Bw
F_net   = F_gross − Wi Bw − Gi Bg
Eo      = Bo − Boi + (Rsi − Rs) Bg
Eg      = Boi (Bg/Bgi − 1)
Efw     = (1 + m) Boi (cf + Swi cw) (pi − p) / (1 − Swi)
E       = Eo + m Eg + Efw
Y       = F_net − We
N       = sum(E Y) / sum(E²)
~~~

This Havlena–Odeh variant estimates the through-origin slope for **specified** gas-cap ratio m and specified aquifer support. It does not jointly identify m, influx and OOIP. The synthetic oil example has known N = 300,000 Sm³, m = 0.10, Swi = 0.20, rock compressibility 4×10⁻⁵ per bar and water compressibility 3×10⁻⁵ per bar. The sample generation and inverse calculation are a known-answer check. They provide no field validation.

Drive fractions divide oil/solution expansion, gas-cap expansion, rock expansion, connate-water expansion, influx and injection by gross withdrawal. Inspect the residual before trusting a fit. Pressure reversal may give signed contributions. Zero denominators are blank. Campbell uses F_net/E versus Np with influx uncorrected. For the separate dry gas sample, the conventional Cole quantity is (Gp Bg + Wp Bw)/(Bg − Bgi) versus Gp. It assumes no injection and negligible rock expansion. A trend alone cannot diagnose an aquifer uniquely.

### Aquifer functions

Use average tank pressure as an approximate boundary pressure here. Each example coefficient is illustrative. No calibration has been attempted.

- Schilthuis rate = J (pi − p), J = 0.5 rm³/day/bar. Trapezoidal integration between surveys.
- Hurst modified steady rate = C (pi − p) / ln(t/time_scale), C = 2 rm³/day/bar, time_scale = 3 days. Set the initial rate to zero. Reject noninitial t ≤ time_scale. This is the modified steady-state formulation, not a full van Everdingen–Hurst superposition.
- Carter–Tracy uses dimensionless time tD = t / 10 days and B = 10 rm³/bar. Each update adds ΔtD [B Δp − We(previous) pD′] / [pD − tD(previous) pD′]. The implementation differentiates the rational infinite-acting pressure approximation through tD = 100 and uses a logarithmic late-time expression after that. Survey spacing and selected parameter values matter.

### Injection and production diagnostics

samples/wells.csv uses interval-average water injection qi, producer oil qo and water qw in consistent m³/day, bottom-hole injector pressure bhp and average reservoir pressure pavg in bar. Rates in row j apply to the interval ending on day j. Hall integrates positive-injection periods of (bhp − pavg) dt against cumulative injected volume. The sample changes imposed resistance after day 360. A slope change needs operational corroboration. Chan uses WOR = qw/qo and its ordinary time derivative on contiguous valid runs. The log plot omits nonpositive points. Signed derivatives are retained in results/diagnostics.csv. No automated coning or channeling labels are assigned.

### Buckley–Leverett

For mobile saturation s = (Sw − 0.20)/0.60 bounded to [0,1], krw = 0.35 s², kro = 0.85 (1 − s)². Viscosities are 0.6 and 3 cP respectively. Water fractional flow is water mobility divided by total mobility. The Welge slope maximizes fw/(Sw − Swi) for this fluid. Its reciprocal gives 0.4365304 pore volumes injected at breakthrough. Multiplying by PV/rate gives 515.65 days at 400 rm³/day for a hypothetical uniform line with PV = 472,500 rm³.

The explicit 1D test starts at Swi and records when the last cell crosses half the saturation jump. Relative timing error fell from 3.51% at 50 cells to 0.316% at 800 cells. This threshold is a numerical front marker. It differs from first detectable water. It does not verify the 2D solver against an independent simulator.

## 2D experiment and units

The model is a horizontal 21 × 15 Cartesian grid. Each cell measures 25 m × 25 m × 12 m. Origin is the northwest cell. Injection cells are at (row, column) (4, 2) and (12, 2). Producing cells are (4, 20) and (12, 20). Both producer cells are fixed at 200 bar. External boundaries are closed. The default total pore volume is 472,500 rm³ and the initial reservoir oil volume is 378,000 rm³. The historical surface tank is a separate case.

### Pressure and water transport

- The tensor is diagonal in the grid axes. Kx controls flow between columns and Ky between rows. The synthetic high-Kx channel and low-Kx baffle retain the previous geometry. Ky/Kx varies smoothly from 0.253 to 0.750. Porosity varies from 13.13% to 25.13% using a centred log-permeability trend plus a sinusoidal variation. See [rock.py](floodplan/sim/rock.py) for the exact construction.
- For a square cell, the face conductance is C × thickness × 2/(1/K_left + 1/K_right) × upstream total mobility. Each K is the grid-normal permeability. The solver iterates until the mobility selection agrees with the calculated flow direction to tolerance. C converts mD, cP and bar to m³/day with SI geometry. The sparse pressure equation balances all outward face fluxes against each prescribed injection rate. Producer rates follow from the inward fluxes.
- Each water flux uses the upstream fractional flow times total face flux. Water enters the injection cells at unit water fraction. Producers withdraw water at the local fractional flow times their liquid rate. Incompressibility forces total production to equal total injection.
- The saturation increment is Δt × net water inflow / PV_i, where PV_i = 7,500 × φ_i rm³. For every pressure block choose enough equal transport substeps that 4 Δt max_i(outflow_i / PV_i) ≤ 0.65. Outflow includes production. Four bounds the derivative of the specified water fractional-flow function. The most restrictive cell controls the time step.
- Pressure is recomputed every half day for the first 30 days, then every ten days. Transport uses the latest pressure fluxes. The reported peak is the largest sampled pressure across all pressure solves. No interpolation is used to infer the exact continuous peak.
- Oil inventory is Σ PV_i(1 − Sw_i). Recovery divides cumulative produced oil by the initial inventory. Water storage change is Σ PV_i(Sw_i − Swi). At each transport update the code checks the saturation bounds and tracks both cumulative phase residuals. Each pressure solve records the maximum absolute cell flux imbalance.

This model omits gas, gravity, capillarity, compressibility, off-axis tensors, fracture flow, well indices and wellbore pressure losses. Cell pressures cannot substitute for measured bottom-hole pressures. The scalar tank estimate is independent of the incompressible model.

### Verification results

| Check | Result in the packaged run |
| --- | --- |
| Independent tests | 58 passed, including field data checks, schedule ranking, surrogate evaluation, uncertainty, Monte Carlo, two-axis pressure, series resistance, inverse pressure scaling, single-step storage, symmetry, CSV validation and 1D displacement |
| v0.2 regression with original controls | All 1,295 records reproduced for oil, water, running peak and recovery, within 10⁻⁶ in each recorded unit |
| Worst absolute phase residual over 35 reference plans | 2.64 × 10⁻⁸ rm³, below the 10⁻⁵ rm³ gate |
| Worst local pressure-equation imbalance | 7.11 × 10⁻¹² rm³/day or less |
| Time refinement over all plans | Maximum oil difference 0.0752%, maximum peak difference 2.349 bar. No change to the 350-bar classification or highest-margin feasible plan |

An initial test with pressure updates every ten days from the start differed by up to 9.24 bar from five-day updates. That exceeded the 5-bar tolerance. The current tighter startup schedule resolves the early pressure rise more closely. The comparison now halves both time intervals and the transport safety factor (0.25 days, then 5 days, factor 0.325). The v1 regression limits are 0.1% oil relative to the finer run and 2.5 bar peak difference. See [all comparisons](results/refinement.csv) and [test log](results/checks.txt).

The v0.2 fixture comes from the archived project history.csv. It checks compatibility. Rock sensitivity comparisons use the improved time controls throughout. The time study estimates sensitivity to the chosen updates. Spatial convergence and field performance remain unverified. The [separate Egg study](ensemble/README.md) includes 100 realizations and three temporal refinement checks.

The 36 reporting intervals each last 30 days. At interval end day t, cash flow = 300 × oil − 9 × water injected − 12 × produced water, in USD using interval volumes at reservoir conditions. Discount by (1 + 0.10)^(t/365). These are assumed net values per rm³, not quoted prices per stock-tank barrel. Capital cost, taxes, fixed costs and terminal value are excluded. The objective is discounted operating margin. There is no shut-in option. The pressure constraint is checked at pressure solves.

## Data and verification map

- [results/surrogate](results/surrogate) holds the split, weights, calibration errors, test histories, spatial scores and paired timings.

- [results/ensemble](results/ensemble) contains 12,000 monthly records, input fingerprints, three time-refined runs, Monte Carlo frequencies, forecast tables and the verification summary. [Reproduction instructions](ensemble/README.md#reproduce) cover offline checks and full simulation.

- results/grid.csv holds Kx, Ky, porosity, Ky/Kx and PV. results/history.csv holds cumulative oil, water, injected and stored change in rm³. qo and qw are interval-average rm³/day. wc, rf and north are fractions. Peak and errors are running values. Day zero has no interval rates.
- results/plans.csv contains the 35 reference rankings before sorting. results/data.json contains display maps and report series. Pressure is rounded to 0.001 bar, saturation to five decimals. Conservation uses the unrounded states.
- results/tank.csv, cole.csv, diagnostics.csv, welge.csv and front.csv contain the Phase 1 calculations. Rebuild with python phase1.py or rebuild the integrated dashboard with python build.py.
- verify.py reruns the 2D regression and refinement cases. Tests use unittest and are pytest-compatible. The packaged run used Python 3.12 with unittest. check_ui.js checks dashboard calculations and generated markup with a simulated DOM. The Streamlit routes were exercised with stubbed widgets. See the [Actions logs](https://github.com/athasfin/FloodPlan/actions) for hosted test results. The browser job checks the offline dashboard and, on pushes to main, the [published site](https://athasfin.github.io/FloodPlan/). GitHub Pages serves the tested FloodPlan.html as index.html from the root of the gh-pages branch. Refresh that copy when releasing a new dashboard. Docker and Streamlit rendering require separate checks.

## Next research gates

1. Test spatial convergence and add capillarity and well control switching. The 2D planner retains fixed pressure cells. The 3D Egg extension uses Peaceman well indices and scheduled injection rates.
2. Evaluate the interval on fresh geologies and compare the hybrid with alternative surrogates across injection schedules. Keep the existing test set frozen.
3. Add well-specific allocation, BHP limits, water capacity and shut-in choices. Expand full simulation to joint rate changes and independent geologies. Closed-loop control requires measurement updates and repeat optimization.
4. Obtain reconciled injection allocation, bottom-hole pressures and field PVT before attempting a Volve history match. Test calibrated forecasts on a separate field.

## Technical reading

- [DuMuX handbook, two-point flux and grid orthogonality](https://dumux.org/docs/handbook/releases/3.2/dumux-handbook.pdf#page=35) and [SINTEF, solvers for incompressible immiscible flow](https://www.sintef.no/contentassets/8af8db2e42614f7fb94fb0c68f5bc256/mrst-book-2016.pdf)

- [Whitson static material balance](https://manual.whitson.com/modules/material-balance/static_mb/) and [Pletcher, SPE 75354](https://blasingame.engr.tamu.edu/z_zCourse_Archive/P324_03A/Lecture_Refs_%28pdf%29/P324_Mod2_01_Pletcher_%28Add%29.pdf)
- [Aquifer influx equations and response approximation](https://conference.umat.edu.gh/wp-content/uploads/2020/08/Comparison-of-Analytical-and-Numerical-Water-Influx-Models-in-Bottom-Water-Reservoir.pdf) and [Hurst modified steady-state and Carter–Tracy notes](https://www.opacourses.com/uploads/blogitem/pdf/45464290.pdf)
- [SPE Hall plot application](https://jpt.spe.org/conformance-control-and-proactive-reservoir-management-improve-deepwater-production) and [Chan, SPE 30775](https://doi.org/10.2118/30775-MS)
- [Welge construction](https://perminc.com/resources/fundamentals-of-fluid-flow-in-porous-media/chapter-4-immiscible-displacement/buckley-leverett-theory/) and [SINTEF incompressible flow](https://www.sintef.no/projectweb/mrst/modules/incomp/)
- [Egg benchmark paper](https://doi.org/10.1002/gdj3.21) and [OPM reference manual](https://opm-project.org/wp-content/uploads/2023/06/OPM_Flow_Reference_Manual_2023-04_Rev-0_Reduced.pdf)
