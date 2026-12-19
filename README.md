# Midwest Solar Analytics

A local research workspace for a semester engineering project. Enter a Twin Cities solar permit, inspect the estimated days to closure, maintain completed projects and compare regression experiments.

**Release decision: research only.** On 700 later permits, the selected forest missed by 51.20 days on average. A city and property median missed by 45.29 days. Do not schedule crews or quote completion dates from this model.

[Project brief](output/pdf/Midwest-Solar-Analytics.pdf) · [Data and ML methods](docs/methods.md) · [Interview guide](docs/interview.md) · [Operations](docs/operations.md) · [Audit](docs/audit.md)

## Start a fresh local copy

Use Docker Compose, OpenSSL and an empty PostgreSQL volume. Run the first line once per new installation. Never replace credentials on an existing volume.

```sh
test -f .env || (umask 077; while read -r key; do if [ "$key" = PGDATABASE=msa ]; then echo "$key"; continue; fi; printf '%s%s\n' "$key" "$(openssl rand -hex 32)"; done < .env.example > .env)
docker compose build web
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py import_data
docker compose run --rm web python manage.py train_models
docker compose run --rm web python manage.py createsuperuser
docker compose up -d
```

Training runs the installer-inclusive 400-trial study on a fresh database. The earlier comparison without installer is preserved in reports/without_installer.json. The database holds the live model, experiments and predictions. Nothing fetches records at runtime. The minimized compressed input is a frozen import fixture. Keep the repository private.

Open [Django](http://127.0.0.1:8012) to estimate or edit projects. [Streamlit](http://127.0.0.1:8512) shows the original benchmark next to current dataset counts. [FastAPI](http://127.0.0.1:8013/docs) uses the same predictor as Django. See the runbook before connecting to any network.

For an existing installation use `docker compose up -d`. After code changes run `docker compose build web`, apply pending migrations, then start the services. Run `docker compose run --rm web pytest -q` for isolated PostgreSQL tests. Stop with `docker compose down` to retain the volume.
