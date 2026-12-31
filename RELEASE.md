FloodPlan v1.0.0 brings the waterflood planner, Egg simulations, ML forecasts and Volve field history together in a single offline dashboard.

[Open the dashboard](https://athasfin.github.io/FloodPlan/) · [Read the engineering audit](https://github.com/athasfin/FloodPlan/blob/v1.0.0/AUDIT.md) · [Reproduce the results](https://github.com/athasfin/FloodPlan/tree/v1.0.0#run-python-locally)

### What changed

- Ran the full simulator on 60 neighboring schedule and geology combinations. At 50% downside weight the selected schedule led the nearest alternative by $0.123M. The same 20 test geologies were reused.
- Added pressure-screen and ranking regression gates, time-step work limits and checks for invalid volumes, time series and cash-flow inputs.
- Added navigation, input warnings, a loss warning and OPM Flow pressure comparisons in the ranking download.
- Added offline container checks and release checksums.

### Choosing a download

Open the HTML asset in a modern browser for interactive results. Extract the ZIP for source, tests, sample inputs and reference outputs. SHA256SUMS.txt covers both files.

These are research examples. The Egg comparison checks a local neighborhood under assumed costs. Volve provides observed field history. Neither establishes safe field operating limits or a calibrated field forecast.
