# Midwest Solar Analytics

Estimates days from solar permit issuance to project completion or permit closure.

## Synthetic demo

A Madison estimate and model results across 4,000 simulated projects in five Wisconsin cities.

[![Django form with a 29.5-day estimate and its four largest model adjustments](screenshots/estimate.png)](screenshots/estimate.png)

## Quick start

Requires Docker Compose, Bash, Python 3 and OpenSSL. Run one command on a trusted host.

```bash
bash workspace.sh synthetic  # 4,000 simulated Wisconsin projects
bash workspace.sh public     # 3,500 Minnesota permits
bash workspace.sh private    # CSV or Excel import
```

Create a staff account when prompted. Open [Project data](http://127.0.0.1:8012/dataset/), verify the import and select **Train and evaluate**.

[Estimate](http://127.0.0.1:8012/) · [Analytics](http://127.0.0.1:8512/) · [API](http://127.0.0.1:8013/docs)

## XGBoost holdout results

| Target | R² | MAE |
|---|---:|---:|
| Simulated completion | 0.881 | 7.09 days |
| Public permit closure | −0.077 | 53.58 days |

A median lookup beat XGBoost on public permits (45.29 days MAE).

## Model diagnostics

![Streamlit dashboard comparing predicted and simulated durations for 800 held-out projects by city](screenshots/validation.png)

| Duration distribution | Feature importance |
|---|---|
| [![Simulated project durations in 15-day bins](screenshots/dataset.png)](screenshots/dataset.png) | [![Mean absolute SHAP contributions in days for the synthetic model](screenshots/shap.png)](screenshots/shap.png) |
