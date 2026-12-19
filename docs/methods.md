# From a permit to an estimate

## 1. What the label means

The estimand is expected calendar days from permit issuance to recorded closure, conditional on observed closure in 0–365 days. This is an administrative proxy. It mixes construction, inspection and paperwork. We cannot infer the physical installation date, probability of eventual closure or days to grid interconnection. The one-year condition is unknown at prediction time, which limits prospective use.

The original client spreadsheet was the motivation. No client rows were available here. The rebuild uses two Minnesota cities. A unique city and normalized address is a site proxy, not proof of one physical installation.

## 2. Source decisions

| Register | Input | Mapping |
| --- | --- | --- |
| [Minneapolis CCS permits](https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/CCS_Permits/FeatureServer/0) | 3,664 archived public rows through 2026-08-06 | issueDate to completeDate, Closed status. Solar PV text rule in tools/snapshot.py. Res marks residential. Applicant approximates installer. Use archived value as permit_Value. |
| [Saint Paul approved building permits](https://services1.arcgis.com/9meaaHE3uiba0zr8/arcgis/rest/services/Approved_Building_Permits/FeatureServer/0) | 3,789 rows downloaded for this rebuild, observed through 2025-06-30 | ISSUEDATE to FINALDATE, Finaled status. Electrical Permit with Solar PV Systems subtype avoids parallel building permits. WORK_TYPE beginning Residential marks housing. EST_VALUE_OF_WORK and CONTRACTORNAME supply the other fields. |

Both searches matched solar or photovoltaic text. Saint Paul also matched solar subtypes. The Minneapolis live request failed after a changed field and a retry, so the archived municipal CSV supplied that city. Saint Paul timestamps were converted from epoch milliseconds to dates without a local timezone shift. Dates may differ by one day from local records. Observation cutoffs use the latest observed register dates as proxies for completeness.

The [Minneapolis open data policy](https://www.minneapolismn.gov/government/charter-and-code-of-ordinances/city-policies/open-data-policy/) describes public access. Public access alone does not establish unrestricted redistribution rights. Confirm both cities' terms before external distribution. No private client data, street addresses, owner names, free text or personal contractor names are in the import fixture. Dates and valuations can still identify a public record. Restrict access to the project team.

[SolarTRACE catalog](https://data.nlr.gov/submissions/160) describes published median timelines. We could not establish interchangeable project rows from that description. No Kaggle mirror was preferred over traceable municipal records. Kansas City was unnecessary once two sources cleared the target. Utility market aggregates lack a verified project join here.

## 3. Cleaning ledger

The raw local export is reduced once by tools/snapshot.py. It assigns permit tokens and city-specific address tokens after uppercasing and stripping punctuation and spaces. It retains only a fixed list of company aliases and a fallback. Permit and address codes are for matching only. The fixed import file is fixtures/permits.csv.gz. Its uncompressed digest is docs/snapshot.sha256. import_data verifies that digest, stores the minimized original snapshot and runs solar/cleaning.py in one transaction. A repeat import leaves staff changes intact.

| Sequential rule | Removed | Remaining |
| --- | ---: | ---: |
| Candidates | 0 | 7,453 |
| PV scope and permit type | 2,328 | 5,125 |
| Missing identifiers or invalid issue date | 0 | 5,125 |
| Repeated permit token | 35 | 5,090 |
| Later permit at the same city and site | 336 | 4,754 |
| Less than a full year of potential follow-up | 632 | 4,122 |
| Missing or unconfirmed closure | 277 | 3,845 |
| Outside 0–365 days | 345 | 3,500 |

Counter records the first exclusion only. Sorting by issue date then permit token before deduplication avoids choosing projects because they happened to finish quickly. This can discard a valid replacement project. Addresses may merge apartments or split spelling variants. Text matches and company aliases can misclassify projects. The estimate uses 2,208 Minneapolis and 1,292 Saint Paul observations.

Two missing or nonpositive valuations survive with a missing flag. Impute the median **inside each training fold**. Never impute the target. The descriptive upper fence Q3 + 1.5 × (Q3 − Q1) flags 191 durations but does not remove them. A separate fold-local IQR experiment removed long and short training tails only. Real delays matter, and the experiment performed worse. The one-year scope already excludes very late outcomes. Both censoring and selection can bias results.

## 4. Development design

A chronological split asks how the model performs on later permits. A shuffled split would let newer contracts influence estimates for earlier ones. Reserve the newest 20% by issuance, preserving day ties. The test begins 2024-03-19. Require training issue date + 365 days strictly before each evaluation boundary. This embargo costs 478 records at the outer boundary, leaving 2,322 development and 700 test rows. It prevents selecting only fast finishers near a cutoff. Its cost is stale training information.

Start with approximately 40% of development history and advance across five contiguous validation blocks. Reapply the full-year gap to every training window. Training sizes are 598, 833, 1,039, 1,370 and 1,585. Validation sizes are 277, 278, 278, 282 and 279. No label-derived contractor history or queue size enters the model. These tests simulate later dates in the same cities, not unseen cities. The source schema and alias list were inspected across the extract before splitting, so this is a retrospective benchmark rather than a prospective trial.

Features available at issue are city, residential flag, log(1 + valuation), missing-value flag, sine and cosine of calendar month, year relative to 2020 and 13 company indicators with an unknown reference. The month pair makes December adjacent to January. Log valuation compresses high costs. Valuation and contractor are assumed observable at issue. Retrospective registers cannot prove that fields were never revised. Year can encode changing market conditions but trees cannot extrapolate beyond observed splits. Company indicators describe associations and can magnify an installer mix shift.

StandardScaler learns means and scales on the training subset. Scaling makes Ridge penalties comparable and leaves tree ordering intact. The common pipeline keeps train and serve transformations identical. The spreadsheet equivalent of a standardized linear model has raw slopes b_j / scale_j and intercept b_0 − sum(b_j × mean_j / scale_j) on the engineered columns. Predictions are clipped to the defined interval.

## 5. Comparison and optimization

Optimize pooled validation R² = 1 − SSE / SST across the same 1,394 out-of-fold observations. This weights records equally and, for fixed labels, minimizes squared error. It differs from averaging fold R² because each fold has its own mean. MAE averages absolute error in days, RMSE gives large misses extra weight, median absolute error describes a typical miss, and signed bias is prediction minus observation.

| Candidate | Pooled R² | MAE (days) | Rationale |
| --- | ---: | ---: | --- |
| Training mean | −0.013 | 56.62 | Squared-loss constant |
| Training median | −0.108 | 53.62 | Absolute-loss constant |
| City × housing median | −0.079 | 52.45 | Transparent lookup with global fallback |
| Ordinary least squares | −0.101 | 56.11 | Spreadsheet additive coefficients |
| Ridge | 0.033 | 54.58 | L2 shrinkage stabilizes sparse company coefficients |
| Default XGBoost | −0.181 | 57.54 | Untuned reference |
| Random forest | **0.1313** | **50.41** | Bootstrap trees average noisy nonlinear relationships |
| Gradient boosting | 0.1269 | 50.55 | Trees sequentially fit residuals |
| XGBoost | 0.1269 | 50.60 | Regularized boosting with row and feature sampling |

Optuna TPE with seed 42 searches promising parameter regions by contrasting prior good and weaker trials. Each feature set received 25 Ridge, 75 forest, 100 gradient boosting and 200 XGBoost trials. Two studies per family give 800 completed trials, 4,000 tuning fits and 815 finished MLflow runs including repeated reference evaluations. Counts describe this local database. Fresh training runs only the final feature set. Study storage uses PostgreSQL tuning and tracking schemas. Search ranges and sampling distributions live in solar/search.py. Depth and leaf support limit tree complexity. Lower learning rates generally need more trees. Subsampling decorrelates fits. XGBoost L1 and L2 penalties shrink leaf weights. Different budgets mean this compares chosen procedures, not every possible configuration.

The forest won by 0.0044 R² over boosting. Treat this as a near tie. Trial 74 used 125 trees, depth 7, minimum leaf 22 and feature fraction 0.5973. XGBoost trial 194 reduced CV MAE by about 12.1% relative to default XGBoost. No 23% claim follows from this run. Logistic regression estimates class probabilities and does not directly predict days.

## 6. Diagnostics and decision

Before including installers, tuned forest R² was 0.0389. Holding final forest parameters fixed, dropping installers gave 0.0252, dropping calendar information 0.0692, dropping city 0.1212, and dropping year 0.0595. A basic property and cost model gave 0.0251. Training with IQR trimming gave 0.0612. A log-target fit inverted with expm1 gave −0.0067. That inverse favors a geometric center instead of the arithmetic mean needed for squared error. These sensitivity checks reuse validation rows and are not independent performance estimates. See reports/diagnostics.json.

Training fold R² rises from 0.184 to 0.256, while validation R² spans −0.177 to 0.244. Signed bias moves from +26.4 to −32.9 days. This instability calls for caution about regime changes and overfitting. We did not choose a second winner after inspecting the holdout.

The frozen development fit scored **R² −0.0601, MAE 51.20, RMSE 66.64, median absolute error 39.97 and bias +7.35 days**. The training mean had RMSE 64.72 and the grouped median had MAE 45.29. Negative R² means the forest squared errors exceed those of the test mean. Minneapolis MAE was 49.94 (648 rows) and Saint Paul 66.89 (52 rows). The different snapshot cutoffs skew the city mix. Geographic shift is plausible but does not establish causality. This model fails the scheduling release criterion. A future evaluation needs fresh unexamined labels and more timely project data.

The demo refits the fixed configuration on all 3,500 rows. Its accuracy is unmeasured. Staff changes trigger a new fit only when explicitly requested. Historical benchmark scores never become validation scores for new versions. TreeSHAP decomposes the original evaluation forest's output into a base and feature contributions in days. Streamlit shows mean absolute contributions over the test set. Django explains the active fit, so base values can differ. An absent indicator also shifts predictions. SHAP does not measure causal effects.

See reports/benchmark.json for predictions and diagnostics. Run tools/diagnostics.py via the Django shell on the original imported records to reproduce the sensitivity checks. Rerunning them after staff changes answers a different question.

## 7. Replacing the data safely

The model accepts a six-column table, independent of Django. solar/repository.py reads PostgreSQL only for the running app. solar/inputs.py validates a DataFrame or list of records and maps issue-time features. solar/ml.py imports neither Django nor any raw-source readers. Its fit, validation and score functions work in memory. The required fields are city, residential (boolean), issued and finished (ISO calendar dates), cost (positive numeric dollars or empty) and installer (unknown is allowed). Preserve the same target meaning and enforce follow-up, deduplication and provenance in the source adapter before calling prepare.

For a separate experiment, use Python 3.12 with the pinned dependencies and run the following from the repository root. Use a file outside Git, with its own source label. This example never writes to the active database or MLflow.

```python
import pandas as pd
from solar.inputs import prepare
from solar.ml import folds, split, validate

rows = prepare(pd.read_csv("data/alternative.csv"))
development, untouched = split(rows)
windows = list(folds(development))
for family in ("Linear", "Ridge", "Forest", "Boosting", "XGBoost"):
    print(family, validate(family, {}, windows)["r2"])
```

For synthetic work run `pytest tests/test_inputs.py`. The generated alternating costs have a known linear relationship with durations. This verifies signal recovery without reading real records. Never combine synthetic and observed scores. Data in another region requires a corresponding city vocabulary in solar/inputs.py and matching application choices. Different target definitions or predictors require a separate schema and evaluation plan. Never swap the published fixture silently.

To reproduce the earlier no-installer search, use the isolated code revision 1d07f9a with the original columns (omit installer from the canonical snapshot, update the digest) in a disposable database. The historical report is checked in. The installer list in the later study was based on names across the full extract. Ambia Energy occurred only in the holdout and Blue Raven appeared after development. This reveals category availability, not their outcomes. Freeze a list before collection or learn categories inside each fold for a prospective test.

Source preparation details for the original local exports follow. Minneapolis used UPPER(comments) LIKE '%SOLAR%' OR UPPER(comments) LIKE '%PHOTOVOLT%'. Read the archived minneapolis_ccs_permits_solar.csv with pandas, rename value to permit_Value, convert issueDate and completeDate to epoch milliseconds and save records-oriented data/archived.json. Saint Paul used SUB_TYPE IN ('Solar','Solar PV Systems') OR UPPER(FOLDERDESCRIPTION) LIKE '%SOLAR%' OR UPPER(FOLDERDESCRIPTION) LIKE '%PHOTOVOLT%', ordered by PERMITNUMBER in 1,000-row pages. Save feature attributes as data/s.json. Run `python -m tools.snapshot`. Raw exports remain local. A fresh portal query may differ from the frozen input. For exact reproduction always use the shipped compressed fixture.

## 8. Reading the interface

Local explanations add together the 13 company indicator contributions, the two seasonal coordinates and the valuation plus missing flag. This makes the six displayed categories understandable without one-hot encoding terminology. The estimate card shows only the four largest absolute adjustments. The API returns all six. Rounding can change their displayed sum slightly. Streamlit deliberately retains the individual feature names for technical review.
