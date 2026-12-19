# Midwest Solar Analytics

A semester engineering project to help a solar team estimate installation timelines. The team initially proposed putting linear regression coefficients in the client's spreadsheet. This rebuild keeps that approach as the benchmark. A more complex model needs to demonstrate a useful improvement on later projects.

The client originally supplied a workbook. This repository contains no client records. The rebuild will use a separately documented public dataset. The planned interface will let staff inspect estimates, add or remove projects and deliberately retrain after reviewing changes.

## Phase 0

The development server displays the project title. Django uses PostgreSQL for its built-in authentication and session tables. There are no installation records or fitted models yet.

## Run locally

Install Docker with Compose and start its engine. From a fresh clone, generate local credentials once in a shell with OpenSSL installed.

```sh
(umask 077; while read -r key; do printf '%s%s\n' "$key" "$(openssl rand -hex 32)"; done < .env.example > .env)
docker compose build web
docker compose run --rm web python manage.py migrate
docker compose up -d web
```

Open http://127.0.0.1:8012/. Keep the same .env while the database volume exists. Rebuild the web image after code changes with `docker compose up -d --build web`.

## Verify and stop

```sh
docker compose exec web python manage.py check
docker compose exec web python manage.py migrate --check
docker compose exec web pytest -q
docker compose down
```

The tests use a separate PostgreSQL test database. Stopping Compose retains the development volume. The server is for local development only.

## Review checkpoints

Each phase ends with a review before implementation continues. Keep rationale in documentation and omit inline code comments.

| Phase | Evidence for review |
| --- | --- |
| 0. Foundation | Private Git history, reproducible Django startup, migrations and tests |
| 1. Collection | Frozen public sources, licenses, checksums, milestone definitions and candidate project counts |
| 2. Storage | Validated one-time import, database constraints and duplicate protection |
| 3. Exploration | Missingness, duration distributions, geography and incomplete follow-up |
| 4. Cleaning | Reconciled exclusion counts, imputation decisions, outlier sensitivity and over 3,000 unique eligible installations |
| 5. Validation | Issue-date features, five chronological folds, label availability checks and a locked later test period |
| 6. Comparison | Spreadsheet-compatible linear baseline, simple benchmarks, Ridge, random forest, gradient boosting and XGBoost |
| 7. Tuning | Optuna searches and MLflow records with identical validation periods |
| 8. Selection | Validation R², errors in days, fit diagnostics, feature comparisons and final holdout results |
| 9. Explanations | SHAP outputs in verified units |
| 10. Application | Django workflows, FastAPI inference, Streamlit charts and operational tests |
| 11. Documentation | Reproducible methodology, one-page summary and interview materials |
| 12. Audit | Independent fresh-context reviews, fixes and release verification |

## Initial decisions

Estimate calendar days from permit issuance to documented completion. Check what each source means by completion before pooling records. An inspection date may differ from physical installation. Count unique projects after cleaning and distinguish client work from public records.

Keep collection offline so the application can reproduce a training run without external portals. Compare the linear formula with tuned alternatives using the same information available at issuance. Prefer a simpler model when added complexity does not measurably help. Record each later decision with its evidence and limitations.
