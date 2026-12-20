# Midwest Solar Analytics

Estimates days from solar permit issuance to project completion or permit closure.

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
