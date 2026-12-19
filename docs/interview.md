# A 45-minute conversation

Screen-share the [one-page brief](../output/pdf/Midwest-Solar-Analytics.pdf). Use these questions as branching points. Only claim semester work you remember doing. The current measurements describe the private rebuild and cannot establish historical performance.

## Opening, about five minutes

Why did a spreadsheet make sense? The client already used it. Coefficients could be inspected without running Python. The proposal for a form addressed repeat data entry, mistakes and model updates. The team's simple approach remains a useful comparison. Explain your responsibility for aggregation, cleaning and ML, then ask which part the engineer wants to unpack.

## Data, about ten minutes

- What is a row? The first eligible solar permit at a normalized site, using one permit pathway per city. A site is an imperfect proxy for a project.
- Why only two cities? Both had issue and closing milestones. State the city skew and why adding incompatible records could change the label.
- Why can completion bias a sample? A permit issued last week has only had a week to complete. Requiring a full observation window reduces that bias. Excluding projects beyond a year still conditions the result on something unknown at prediction time.
- What data would you request? The actual installation milestone, the date the client needs to forecast, historical field revisions, unfinished cases and reason codes for delays. Consider time-to-event modeling with right censoring if open cases matter.
- How would you catch leakage? Imagine one installer starts A in January and B in March, then finishes A in April. A's duration is unavailable for B. Here there are no target-derived history features. Verify that editing outcomes leaves inputs unchanged.

## Models and evaluation, about fifteen minutes

- Why linear regression? It minimizes squared residuals with an additive formula. At fixed other inputs, a slope is the fitted change for a unit increase in its engineered feature. Linear association does not imply causation. Logistic regression is appropriate for a yes/no deadline question.
- Why regularize? Ridge adds alpha times the sum of squared slopes. Standardization equalizes penalty units and shrinkage reduces sensitivity to sparse or correlated indicators.
- How do trees differ? Forests average trees trained on bootstrap samples and random feature subsets. Boosting adds trees sequentially to reduce the current loss. XGBoost uses gradients and curvature with explicit regularization. Depth and minimum leaf support control how specific a split can be.
- What did Optuna do? Simulate a candidate across five past-to-future windows. TPE uses earlier search results to propose candidates. The objective was pooled R². MLflow recorded parameters and scores, independently of Optuna's study state.
- Why is the largest validation R² insufficient? Searching hundreds of configurations induces selection optimism. With a small winning margin and variable folds, future performance is uncertain. Reserve the final period, compare against naïve rules and keep a failed result.
- What did the loss choice cost? Squared loss emphasizes large misses and favors the conditional mean. A median minimizes expected absolute error. Ask whether the client cares about a typical delay, a rare major miss or asymmetric costs before selecting a metric.
- Could a synthetic dataset fix the result? It can test mechanics and known signal recovery. It cannot establish real accuracy. Keep it labeled and isolate it from the client-facing data and claims.

## Inspect the failure, about ten minutes

Show Streamlit's comparison table, errors by city and SHAP bars. Compare validation to the later 700 records. Negative R² is possible because the model was worse in squared error than a constant test-mean reference. The development mean had nearly the same value as the test mean. Even the deployable grouped median beat the forest on MAE. Staff should hear this before seeing a date.

Discuss geographic mix, large outliers and administrative delay as hypotheses. The dataset alone cannot isolate their effects. SHAP explains the model's associations. A large installer contribution may reflect geography and selection. It does not measure what switching firms would accomplish.

## Close, about five minutes

Return to the spreadsheet proposal. Would a lookup with sample counts and uncertainty help the client more? Propose freezing a new protocol, gathering a later cohort, and comparing both cost-weighted errors and a transparent baseline before release. Keep the engineering demo separate from a recommendation to use forecasts in the business.

## Evidence-backed résumé wording for the rebuild

- Built a Django research application for solar permitting timelines using 3,500 public records deduplicated by site and an audited PostgreSQL dataset.
- Compared linear and tree regressors across five chronological windows using Optuna and MLflow. Tested 200 XGBoost configurations per feature set and documented a later-period performance reversal.
- Served experimental estimates through FastAPI with local SHAP explanations and Streamlit diagnostics. Measured 11.4 ms p95 across 300 warmed, single-client localhost requests.
