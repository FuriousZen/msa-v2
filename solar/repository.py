import hashlib
import json

from django.db import connection

from solar.inputs import prepare
from solar.models import Installation


def dataset():
    rows = list(Installation.objects.filter(active=True).order_by("issued", "id").values(
        "city", "residential", "issued", "finished", "cost", "installer", "tilt", "work_type", "permit_type", "size_kw", "mount", "battery"
    ))
    digest = hashlib.sha256(json.dumps(rows, default=str).encode()).hexdigest()
    return prepare(rows), digest


def lock_edits():
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(84107)")
