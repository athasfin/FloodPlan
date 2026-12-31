# Geological uncertainty in the Egg waterflood

[Interactive forecasts](https://athasfin.github.io/FloodPlan/#uncertainty) · [All monthly results](../results/ensemble) · [Full rerun with 103 solves](https://github.com/athasfin/FloodPlan/actions/runs/53018847974)

## Experiment

Hold the wells, fluids, grid, porosity and schedule constant. Change the channel permeability field. The [original paper](https://doi.org/10.1002/gdj3.21) distinguishes a standard model from 100 additional realizations. We use the 100 only. The [Week 3 model](../benchmark) remains a separate simulator comparison. No OPM comparison across all 100 is implied.

- **Source** — Jansen and coauthors, [The Egg Model data files](https://doi.org/10.4121/uuid:916c86cd-3558-4672-829a-105c62985ab2), via [Equinor's pinned EVEREST tutorial](https://github.com/equinor/everest-tutorials/tree/dd0c182b067ef8615dd1f5da1c33c77cb09037ca/data/egg). Use the upstream data terms. This repository stores derived quantities and fingerprints. EVEREST ID 0 corresponds to original realization 100.
- **Grid** — 60 × 60 × 7 with 18,553 active cells, 8 × 8 × 4 m each. The ACTNUM tokens match the Week 3 mask. Porosity is 0.20 and initial water saturation is 0.10. The resulting initial oil volume is 854,922.24 reservoir m³ (rm³).
- **Rock** — PERMX equals PERMY. Use explicit PERMZ in mD, including the source's rounding. Member 54 encodes COPY and MULTIPLY, so use 0.1 × PERMX there. The vertical face geometry multiplier is 64/4 = 16 m. The simulator uses harmonic permeability between neighboring cells. Both the raw file and active horizontal and vertical arrays have per-member SHA-256 fingerprints in [case_audit.csv](../results/ensemble/case_audit.csv).
- **Wells** — Eight fully penetrating water injectors each deliver 79.5 rm³/day. Four producers operate at 395 bar bottom-hole pressure. These controls apply to every case. No rate switching or pressure ceiling is imposed. The 2D planner has a different grid, fluid, pressure reference and schedule.
- **Numerics** — [FloodPlan's 3D solver](../floodplan/sim/egg.py) uses incompressible pressure and explicit transport with gravity. It updates pressure daily in the first 30 days and at most every ten days thereafter, with a transport safety factor of 0.78. Reports cover days 30 through 3,600 in 30-day intervals. The first month has no day-zero rate observation.

## How the forecast is calculated

The exact forecast gives each permeability field weight 1/100. At each report we compute [linear sample quantiles](https://numpy.org/doc/stable/reference/generated/numpy.quantile.html) using rank (N − 1)q with zero-based indexing and interpolation. Following the [petroleum exceedance convention](https://jpt.spe.org/update-global-standard-reservesresources-classification-and-definitions), P90 uses q = 0.10, P50 uses 0.50 and P10 uses 0.90. These are conditional synthetic production forecasts. No reserves category is assigned.

The Monte Carlo calculation draws 50,000 whole trajectories with replacement using NumPy default_rng and seed 20270101. One draw selects one realization for every date and variable. Using the [ID frequencies](../results/ensemble/draw_counts.csv) to calculate order statistics avoids a large repeated array. Tests compare the implementation against ordinary sampling and direct percentiles. Resampling adds no geologies. The full 100-member estimate is the primary result because it avoids draw noise.

| Day 3,600 cumulative oil | P90 low | P50 median | P10 high |
| --- | ---: | ---: | ---: |
| All 100, rm³ | 495,038 | 503,235 | 508,208 |
| Monte Carlo, rm³ | 494,898 | 503,035 | 508,206 |
| All 100, recovery | 57.90% | 58.86% | 59.44% |
| Bootstrap 95% interval for each oil quantile, rm³ | 494,194–497,475 | 501,520–504,554 | 507,818–509,496 |

The bootstrap draws 5,000 samples of size 100 with replacement (seed 20270102). Each interval uses the 2.5th and 97.5th percentiles of that quantile across resamples. It measures sensitivity to member selection under exchangeability. The shaded forecast band instead describes between-model spread. It is pointwise, so the band has no guaranteed whole-path coverage. Do not add equal-labeled oil and water percentiles or treat a percentile curve as one physically simulated case.

## Interpretation

![Cumulative oil and the changing width of the middle 80 percent](../results/ensemble/oil.png)

At the widest report on day 900, the middle 80% spans **34,190 rm³**. By day 3,600 the width is **13,170 rm³**. Final totals alone hide the larger difference in production timing. Median water cut in the final 30 days reaches 97.63%. The high water fraction makes water handling worth investigating before comparing operating margins. The run does not establish an economic optimum.

[forecast.csv](../results/ensemble/forecast.csv) has 120 dates × seven measures. The first three estimate columns use all cases, the last three use Monte Carlo. Cumulative volumes are at reservoir conditions. Oil rate is the instantaneous report value. Field pressure is the active-cell average (uniform pore volume). Maximum injector BHP takes the maximum across eight wells on that date. Recovery divides cumulative oil by initial oil. Water cut divides the interval water increment by the 19,080 rm³ interval throughput. For pressure and water cut the high value may be adverse. The target counter uses the share of actual members at or above the target.

## Verification

- 100 distinct active permeability fingerprints, 12,000 ordered records, finite bounded values and monotone volumes. The reference histories have maximum absolute phase error 6.27 × 10⁻⁶ rm³ or less and pressure-equation residual below 8.5 × 10⁻¹⁰ rm³/day. Both solver gates are 10⁻⁵ in their respective units.
- Repeated IDs 0, 49 and 99 at five-day pressure updates after startup and transport factor 0.50. Maximum change in day-3,600 oil relative to the fine run was 0.0109%. The 1% check covers those three endpoints only.
- The largest absolute difference between the exact and sampled day-3,600 oil cumulative distribution functions was 0.264 percentage points, below the one-point consistency gate. This checks the sampler within a fixed ensemble. The project checks are internal and do not establish predictive accuracy in a real reservoir.
- [Full repeated calculation](https://github.com/athasfin/FloodPlan/actions/runs/53018847974) matched all input fingerprints, fine histories, draw counts and the forecast CSV. Three oil readings and ten water readings changed by one unit in the sixth decimal place. The solver residuals also differed slightly. Run the comparison below to quantify these changes.
- Geological uncertainty here covers the supplied permeability scenarios only. Correlated or biased geological scenarios, unknown rock-fluid properties, unmodeled operations and numerical error can shift the forecast. These percentiles have no field calibration.

## Reproduce

From the project root with Python 3.12 and requirements.txt installed, run the offline checks first.

~~~sh
python -m unittest test_ensemble
python -m ensemble.figure
python -c "import build; build.render()"
~~~

To repeat every solve, use **Actions → Egg ensemble → Run workflow** or run the commands below. A full run requires internet access for the upstream includes and substantial CPU time. Each process should use one BLAS thread. In PowerShell use the first two lines. On Linux or macOS replace them with export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1.

~~~powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
python -m ensemble.run --workers 3
python -m ensemble.run --fine --ids 0 49 99 --workers 3
python -m ensemble.forecast
python -m unittest test_ensemble
python -m ensemble.figure
python -c "import build; build.render()"
~~~

The run command verifies cached downloads against the committed audit before solving. Full assembly requires every case in private/ensemble. If using Actions, download the forecast artifact ZIP and compare it against a clean checkout with the following command.

~~~sh
python -m ensemble.compare forecast.zip
~~~
