# Local research operations

## Trust boundary

Use on a trusted single-user development host only. Ports 8012 (Django), 8013 (FastAPI), 8512 (Streamlit) and 55438 (PostgreSQL) bind to 127.0.0.1. The dashboard has no separate login and is readable by local users. The staff-only link is navigation, not access control. Never expose this stack or its database via a public tunnel. The web process runs as UID 10001. Database roles are shared for development, migrations and test database creation. Do not load untrusted database backups or model files. Joblib deserialization assumes trusted records.

Django requires login. Staff can maintain projects. Run `docker compose exec web python manage.py createsuperuser` for a fresh installation. If you lose your password use `docker compose exec web python manage.py changepassword USERNAME`. The original workstation also has a private local analyst account in .env.local. Neither passwords nor client data belong in version control.

## Run and observe

Use `docker compose ps`, `docker compose logs --tail 50 web api analytics` and the two authenticated probes. Health checks the process. Readiness checks the active artifact. Estimates and explanations load the current model version. A small in-process cache is keyed by immutable database version. Restart services after restoring a backup.

```sh
set -a
. ./.env
set +a
curl -fsS -H "Authorization: Bearer $API_TOKEN" http://127.0.0.1:8013/ready
curl -fsS -H "Authorization: Bearer $API_TOKEN" -H 'Content-Type: application/json' \
  -d '{"issued":"2025-03-18","city":"Minneapolis","residential":true,"cost":7200}' \
  http://127.0.0.1:8013/predict
```

Use /health, /metadata and /explain with the same header. Django and FastAPI call the same Python predictor, so the form needs no second HTTP hop. /predict and /explain return research_only=true. If issuing a forecast for a year outside the historical range, tree splits cannot learn a new trend. No estimate is a scheduling commitment.

## Changes and rollback

Add only completed projects with issue-time attributes. Remove marks rows inactive. Restore undoes removal. Staff refitting explicitly creates a new full-data version with fixed parameters. This changes the live estimator but never reruns model selection or overwrites benchmark metrics. New manually entered projects do not carry address identifiers, so verify site identity before entry. A refit is a model update, not statistical calibration of probabilities.

```sh
docker compose exec web python manage.py shell -c 'from solar.models import Release; print(list(Release.objects.values("id","created","active")))'
docker compose exec web python manage.py train_models --restore 1
```

Change 1 to the chosen existing ID. Rollback changes the active version only. It leaves the underlying project edits and prediction history intact.

## Recovery

Back up before editing or upgrading. Keep the dump private. To verify, restore into a new empty database with a unique name.

```sh
mkdir -p data
backup="data/msa-$(date +%Y%m%d-%H%M%S).dump"
db=$(docker compose exec -T web printenv PGDATABASE)
docker compose exec -T db pg_dump -U msa -Fc "$db" > "$backup"
docker compose exec -T db createdb -U msa msa_recovery
docker compose exec -T db pg_restore -U msa --exit-on-error -d msa_recovery < "$backup"
docker compose exec -T db psql -U msa -d msa_recovery -c 'SELECT id,active FROM solar_release'
```

For recovery, point the three application services at the verified copy by setting PGDATABASE=msa_recovery in .env and running docker compose up -d --force-recreate web api analytics. Preserve the previous volume until verification passes. Never start by deleting it.

## Evidence and limits

Use Python 3.12 with requirements.txt and the exported API_TOKEN to run `python tools/benchmark.py` on the host. The benchmark warms ten requests and times 300 authenticated HTTP predictions per concurrency, with one reused input, one Uvicorn process and one persistent HTTP client. reports/latency.json records p50, p95, p99 and throughput for 1, 5, 10, 25 and 50 client threads. The local Docker p95 was 11.4, 47.6, 92.7, 207.3 and 379.5 ms respectively. It excludes SHAP, browser time and external networking. This is not a production SLO.

The software is a local demo. External use needs an authenticated dashboard, transport security, least-privilege credentials, access and retention policies, an approved data license review and a fresh operational evaluation. Do not advertise production deployment.
