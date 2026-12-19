set -eu
cd "$(dirname "$0")"
case "${1:-}" in
    public|synthetic|private) export PGDATABASE="msa_$1" ;;
    *) echo "Usage: bash workspace.sh public|synthetic|private"; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then
    if [[ "$1" != private || ! "$2" =~ ^[a-z][a-z0-9_]{0,31}$ || "$#" != 2 ]]; then
        echo "Optional private workspace name must be lowercase alphanumeric, up to 32 characters."
        exit 2
    fi
    export PGDATABASE="msa_private_$2"
fi
if [ ! -f .env ]; then
    (umask 077; for key in DJANGO_SECRET_KEY API_TOKEN POSTGRES_PASSWORD; do
        printf '%s=%s\n' "$key" "$(openssl rand -hex 32)"
    done > .env)
fi
docker compose up -d --wait db
docker compose build web
if ! docker compose exec -T db psql -U msa -d msa -tAc "SELECT 1 FROM pg_database WHERE datname='$PGDATABASE'" | grep -qx 1; then
    docker compose exec -T db createdb -U msa "$PGDATABASE"
fi
docker compose run --rm web python manage.py migrate --noinput
if [ "$1" = synthetic ]; then
    docker compose run --rm web python manage.py import_data --synthetic
elif [ "$1" = public ]; then
    docker compose run --rm web python manage.py import_data
fi
if ! docker compose run --rm web python manage.py shell -c 'from django.contrib.auth.models import User; import sys; sys.exit(0 if User.objects.filter(is_staff=True).exists() else 1)'; then
    docker compose run --rm web python manage.py createsuperuser
fi
python3 - "$PGDATABASE" <<'PY'
from pathlib import Path
import sys

env = Path(".env")
lines = [line for line in env.read_text().splitlines() if not line.startswith("PGDATABASE=")]
env.write_text("\n".join([*lines, "PGDATABASE=" + sys.argv[1], ""]))
PY
docker compose up -d web api analytics
echo "Workspace: $1 | http://127.0.0.1:8012/dataset/"
