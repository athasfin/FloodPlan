# A hybrid surrogate for the Egg waterflood

[Explore the held-out cases](https://athasfin.github.io/FloodPlan/#surrogate) · [Model weights and results](../../results/surrogate) · [Source data and fixed controls](../../ensemble)

The input is one three-dimensional Egg permeability field. The output is a 3,600-day forecast of cumulative oil, cumulative water and mean pressure every 30 days, plus water saturation and pressure for 18,553 cells on days 360, 900, 1,800 and 3,600. All predicted oil volumes are reservoir m³ (rm³).

This model screens **geology under one schedule**. All eight water injectors deliver 79.5 rm³/day each. All four producers operate at 395 bar. A new injection strategy, well layout or field requires new training evidence. The model has no access to the target geology's production history during prediction. The fast calculation runs forward through the entire known schedule before regression, so this is an offline forecast.

## Reproduction

Install Python 3.12 and the root requirements. The browser demo, Python score tests and archived weight replay require no compiler. From the repository root, run the following to audit the packaged output.

~~~sh
python -m unittest test_surrogate
python -m floodplan.surrogate.figure
~~~

For fresh predictions use Linux or WSL with a C++17 compiler such as g++. The build creates a local shared library. Set the CXX environment variable to select another compatible compiler. The first run downloads the verified mask and the selected public permeability file. Keep one BLAS thread per process.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m floodplan.surrogate.proxy
python -m floodplan.surrogate --id 25 --out private/egg25
~~~

For a local Egg deck use the following command. It requires the same active grid and PERMX, PERMY and PERMZ conventions as the [pinned Equinor files](https://github.com/equinor/everest-tutorials/tree/dd0c182b067ef8615dd1f5da1c33c77cb09037ca/data/egg). Matching the file format alone does not establish that a new grid belongs to the training distribution.

~~~sh
python -m floodplan.surrogate --perm private/ensemble/25.inc --out private/custom
~~~

The output folder receives forecast.csv and fields.npz. For example, to inspect the day-900 saturation array in Python, load the second snapshot into the active locations. The axes are layer, row and column.

~~~python
import numpy as np
with np.load("private/egg25/fields.npz") as data:
    sw = np.full(data["active"].shape, np.nan)
    sw[data["active"]] = data["sw"][1]
    print(data["days"][1], np.nanmean(sw))
~~~

For a complete refit, use **Actions → Rebuild surrogate → Run workflow** or run the commands below after compiling. Reference solves are expensive. Set workers according to available cores and memory. The model is stored as numeric JSON weights. The simulator snapshots stay in private/ml.

~~~sh
python -m floodplan.surrogate.generate reference --workers 3
python -m floodplan.surrogate.generate proxy --workers 3
python -m floodplan.surrogate.train
python -m unittest test_surrogate
python -m floodplan.surrogate.figure
python -c "import build; build.render()"
~~~

The [full simulator jobs](https://github.com/athasfin/FloodPlan/actions/runs/53021487112) and [reduced model jobs](https://github.com/athasfin/FloodPlan/actions/runs/53021658246) generated the two training inputs. Input SHA-256 values are checked against the Week 4 manifest. Full-solver oil and pressure histories were matched back to that archive within 0.000011 in their respective units. Snapshots are saved in single precision, curves and regression use double precision. Small floating-point variations between platforms are expected.

## Model design

1. **Reduced simulation.** The [pressure solver](../sim/egg.py) runs 11 times. The [C++ transport kernel](transport.cpp) advances two implicit 15-day substeps per month, using frozen total fluxes, upstream fractional flow and iterative sweeps. It interpolates the scalar fractional flow on 257 saturation knots. The proxy omits the separate gravity segregation flux in transport. Mean pressures between solves are linearly interpolated. Oil follows from the increase in water storage.
2. **Curve model.** Multi-output ridge regression learns reference minus reduced output across 120 dates. Inputs sample oil, oil increments and pressure from the reduced run at months 2, 5, …, 119. The scales are 10,000 rm³, 2,000 rm³ and 2 bar respectively. Fit-group centering is applied separately inside each fold. Ridge penalty 1.0 minimized five-fold mean validation loss on 60 geologies. Loss adds history oil MAE divided by 1,000 rm³, endpoint oil MAE divided by 1,000 rm³ and mean pressure MAE divided by 0.1 bar. See [scores.json](../../results/surrogate/scores.json) for every candidate.
3. **Spatial models.** Each of four dates has shared ridge coefficients for the two cell residuals. The nonlinear basis includes layer depth, reduced pressures relative to the mean, saturations at multiple snapshots, interactions and piecewise linear saturation terms. Least squares uses accumulated cross-products with a fixed 0.1 diagonal penalty. All seven layers participate. The dashboard shows layer 4 on one shared scale per pair of maps, quantized to 255 colors for display. Metrics use the original arrays.
4. **Physical checks.** Each oil increment is constrained to [0, 19,080] rm³. Water equals injected volume minus oil. Map pressure is shifted to the forecast mean, and saturation is bounded to [0.10, 0.90] and redistributed in proportion to available capacity to match oil displacement. Maximum global storage mismatch was below 10⁻⁵ rm³. This constraint is imposed by construction. It does not imply local conservation or a converged pressure solution in each predicted cell.

## Held-out validation

The [fixed partition](../../results/surrogate/split.json) is a permutation of 100 geological IDs with NumPy seed 501. The first 60 fit the model, the next 20 calibrate an endpoint interval, and the last 20 evaluate the frozen model. Every report, producer response and cell from an ID stays in that partition. The 2,400 test reports and 1,484,240 test cell-date pairs per variable come from **20 independent test units at the geology level**. The test labels were part of the earlier Week 4 public archive, so this is a retrospective model holdout.

| Error, lower is better | Training mean | Reduced physics | Hybrid |
| --- | ---: | ---: | ---: |
| Cumulative oil MAE over 120 dates, rm³ | 6,044 | 2,323 | 655 |
| Day-3,600 oil MAE, rm³ | 4,156 | 1,418 | 567 |
| Day-3,600 oil MAPE | 0.827% | 0.281% | 0.113% |
| Mean pressure MAE, bar | 1.241 | 0.285 | 0.076 |
| First interval above 1% water cut MAE, days | 58.5 | 45.0 | 18.0 |
| Cell water saturation MAE, fraction | 0.0557 | 0.0183 | 0.0136 |
| Cell pressure MAE, bar | 1.485 | 0.304 | 0.098 |

The mean baseline averages only fitting realizations at matching cells and times. The proxy uses the test geology with no learned correction. Day-3,600 R² is 0.980 across geologies, avoiding an inflated score from pooling a common rising trend across dates. Egg 25 had the largest absolute endpoint error, an underestimate of 1,463 rm³ (0.298%). Across all cells and snapshot dates, the 95th percentiles of absolute errors were 0.0475 saturation fraction and 0.418 bar. Breakthrough is resolved only to a 30-day reporting interval.

![Held-out saturation maps and final oil scatter](../../results/surrogate/validation.png)

### The uncertainty interval needs more work

A split conformal interval uses the 19th smallest of 20 absolute endpoint errors in [calibration.csv](../../results/surrogate/calibration.csv). The nominal 90% half-width was 788.12 rm³. Only **14 of 20** held-out totals were inside, with six underpredictions outside the band. The interval is experimental and should not drive risk decisions. This test was left untouched after evaluation. Additional external cases are needed to assess calibration. See [Angelopoulos and Bates on conformal prediction](https://arxiv.org/abs/2107.07511). These model-error intervals have a different purpose from Week 4 geological exceedance quantiles.

### Speed

The first three test IDs in the frozen order were timed in [paired GitHub Actions jobs](https://github.com/athasfin/FloodPlan/actions/runs/53022119591). For each ID the same runner executed one full solve and three hybrid predictions with one BLAS thread. The ratio uses the median of the three predictions. The median paired speedup was **19.37×**. Full and hybrid times separately had medians of 24.85 and 1.31 seconds. Median correction time alone was 6.69 ms over nine calls. These measurements exclude compilation, loading weights, input parsing and disk I/O. The full solver also computes detailed well outputs the surrogate does not provide. Hardware and workload affect these timings.

Inspect [raw timings](../../results/surrogate/timing.json) or repeat with the **Paired simulator timing** workflow. For one local pair run the following after compiling.

~~~sh
python -m floodplan.surrogate.timing 0
~~~

The scientific reference is FloodPlan's synthetic Egg solver. [Week 3](../../benchmark) compared a separate standard Egg case against OPM Flow. The present tests establish neither a 20-case OPM validation nor field accuracy. See [Jansen et al.](https://doi.org/10.1002/gdj3.21) for the original synthetic geological ensemble.
