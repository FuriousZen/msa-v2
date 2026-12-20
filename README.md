# Midwest Solar Analytics

A local app that estimates how many days a solar project will take after permit issuance. Import a spreadsheet, compare regression models and see which project details influenced an estimate.

## Quick start

Start Docker, then run one command from the repository root. You’ll need Docker Compose, Bash, Python 3 and OpenSSL.

| Command | Workspace |
| --- | --- |
| `bash workspace.sh synthetic` | 4,000 simulated Wisconsin projects |
| `bash workspace.sh public` | 3,500 public permits from Minneapolis and Saint Paul |
| `bash workspace.sh private` | Your own CSV or Excel workbook |
| `bash workspace.sh private pilot` | A separate private workspace named `pilot` |

Create a staff account when prompted and open [Project data](http://127.0.0.1:8012/dataset/). For private data, download the template, check your file and confirm the import. Select **Train and evaluate**. Training takes several minutes.

Each workspace has its own PostgreSQL database. Switching workspaces changes the dataset for all local services. Run only on a trusted machine.

[Estimate](http://127.0.0.1:8012/) · [Analytics](http://127.0.0.1:8512/) · [API docs](http://127.0.0.1:8013/docs)

## Results

XGBoost had the highest R² across five time-based validation folds on both datasets. The table shows results on the newest 20% of eligible projects. Each dataset includes only projects that finished within a year.

| Prediction target | Test rows | R² | Mean absolute error |
| --- | ---: | ---: | ---: |
| Simulated project completion | 800 | 0.881 | 7.09 days |
| Public permit closure | 700 | −0.077 | 53.58 days |

The simulation tests whether the model can learn known rules. On public permits, a simple median lookup by city and property type performed better, averaging 45.29 days of error. Permit closure can lag installation. Validate estimates on your own projects before using them for scheduling.
