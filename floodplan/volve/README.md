# Volve field performance audit

[Interactive history](https://athasfin.github.io/FloodPlan/#volve) · [Monthly field series](../../results/volve/field.csv) · [Well observations](../../results/volve/well_months.csv) · [Forecasts](../../results/volve/forecasts.csv) · [Audit](../../results/volve/audit.json)

## Scope and evidence

Volve is a Norwegian North Sea field that used water injection for pressure support. This study applies FloodPlan's production diagnostics and chronological forecast testing to released observations. The Egg model retains its own rock, wells, fluid properties, schedule and economics. No Volve pressure history match, causal injection response or optimal operating strategy has been demonstrated.

- **Production and injection data** from Equinor and the Volve licence partners under the [Equinor Open Data Licence](https://www.equinor.com/energy/volve-data-sharing). FloodPlan transforms and aggregates the workbook for educational analysis. No endorsement is implied. These observations retain their upstream terms.
- **Workbook provenance** via a [pinned public mirror](https://github.com/f0nzie/volve_eclipse_reservoir/blob/0d34eaf1be7003a6c251dea938de3e3738501d71/inst/rawdata/Volve%20production%20data.xlsx). The importer checks its SHA-256 before reading either tab. The hash identifies that copy. It is not a publisher signature. The workbook stays out of Git.
- **External check** from the [Norwegian Offshore Directorate, Volve field 3420717](https://factpages.sodir.no/en/field/PageView/All/3420717), “Production, sum wellbores”. The [reference table](../../results/volve/directorate.csv) uses monthly gross wellbore oil and gas, converted from million and billion Sm³ respectively. Sales volumes use a different accounting basis. The snapshot covers February 2008 through September 2016.

## Audit decisions

The two sheets share a source. Their agreement tests transformation and internal consistency. It cannot establish instrument accuracy. There are 15,634 unique daily well dates, comprising 9,161 production and 6,473 injection records. The importer reconciles 526 well-month keys across seven wellbores and excludes units, summary totals and a separate simulator footer.

| Check | Result and treatment |
| --- | --- |
| Monthly volumes | All 311 comparable values for each of oil, gas and produced water and all 200 comparable injection values agreed within 0.01 Sm³. |
| F-4 in March 2008 | One extra monthly injection value is explicitly zero with no daily numeric entry. This is retained and flagged. February field injection is missing. |
| Missing injection | 782 injection-role records have no volume. Another 15 production rows contain explicit zero WI. The export counts numeric WI entries regardless of role. Missing entries remain blank. |
| Roles | 18 production rows carry a WI well-type label. Flow kind and actual volume columns determine the stream. F-5 last reports positive injection on 6 April 2016 and first reports positive oil on 20 April 2016. |
| Negative water | Four daily entries total −532.17 Sm³. Preserved as signed observations because dropping them breaks monthly reconciliation. Their cause is unknown. |
| On-stream hours | 285 missing and 20 above 24. Rates divide monthly volume by calendar days. Partial months remain in the history. |
| Pressure | No injection-role downhole pressure readings. A Hall slope or pressure-normalized injectivity cannot be validated. |

The workbook contains positive injection from F-4 (16.241 million Sm³) and F-5 (14.089 million Sm³). The Directorate also lists F-1 B as an injection wellbore. No separate F-1 B injection series appears in this workbook. Treat the analysis as coverage of the released records. No independent injection meter series was available.

## Interpretation

![Monthly Volve rates and water cut](../../results/volve/history.png)

Oil and injection rates both reached their highest calendar-month averages in December 2008, at 8,924 and 17,206 Sm³/day respectively. Total reported production was 10,037,080.61 Sm³ oil and 15,318,578.35 Sm³ water. Cumulative water cut was 60.41%. The monthly fraction reached 86.06% in April 2016. Changes in well participation, downtime and allocation can all change aggregate water cut. Coincident changes do not identify individual injector-producer connectivity.

The workbook oil total falls 32,473.39 Sm³ (0.3225%) below the Directorate gross total. The largest monthly oil difference was July 2009 at −14,339.93 Sm³. Gas totals differ by +1.7854%. For example the workbook reports positive March 2008 gas while the external table reports zero. Neither series was rescaled. Differences remain unresolved.

The dashboard uses standard conditions throughout. Water cut is produced water divided by oil plus produced water. The Chan routine computes water/oil and its time derivative on actual month-end spacing. The first derivative is blank. The retrospective derivative never enters forecasts. Surface injection divided by surface liquids omits gas and formation volume factors and must not be interpreted as reservoir voidage replacement.

## Out-of-time monitoring

Use the first 36 months starting April 2008 for the initial training window. At each of 65 monthly origins from April 2011 through August 2016, forecast the next reported average daily rates from earlier months only. Exclude the final partial shutdown month. Inputs are the previous three months of field oil and water rates, optionally including injection. Each expanding fit centers and scales features on prior training rows, uses ridge penalty 10, an unpenalized intercept and a zero lower bound. The reference repeats the previous rate. The data are historical releases, so later revisions may be present.

| Mean absolute error, Sm³/day | Previous month | Ridge with injection | Ridge without injection |
| --- | ---: | ---: | ---: |
| Oil | 390.9 | 481.4 | 476.0 |
| Produced water | 1,209.5 | 1,213.8 | 1,223.8 |
| Injected water | 1,778.7 | 1,520.3 | 1,545.7 |

Injection MAE improved by 14.5% over persistence. The lagged injection feature gave no oil accuracy gain in this test. These results concern recorded operations and cannot validate the synthetic optimizer's NPV estimates at Volve.

## Reproduce

From the project root with Python 3.12, install requirements.txt. The first two commands below are only needed to reimport the workbook. The importer downloads the pinned file when private/volve.xlsx is absent. The remaining steps run offline against the committed tables.

~~~sh
python -m pip install openpyxl==3.1.5
python -m floodplan.volve.importer
python -m floodplan.volve.study
python -m floodplan.volve.figure
python -m unittest test_volve
python -c "import build; build.render()"
~~~

The GitHub Actions volve job downloads and verifies the mirror and checks the derived files for changes. The independent Directorate snapshot is frozen for reproducibility. The offline tests verify dates, totals, missingness, role changes, diagnostic identities, prior-only forecasting and archived predictions.
