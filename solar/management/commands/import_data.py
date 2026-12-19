import gzip
import hashlib
import io
import json
from pathlib import Path

import pandas as pd
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from solar.cleaning import clean
from solar.repository import lock_edits
from solar.models import Installation, Snapshot


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **options):
        lock_edits()
        raw = gzip.decompress(Path("fixtures/permits.csv.gz").read_bytes())
        digest = hashlib.sha256(raw).hexdigest()
        if digest != Path("docs/snapshot.sha256").read_text().split()[0]:
            raise CommandError("Snapshot checksum mismatch")
        if Snapshot.objects.filter(pk=digest).exists():
            self.stdout.write("Already imported")
            return
        if Snapshot.objects.exists() or Installation.objects.exists():
            raise CommandError("Use an empty database for a different snapshot. Site and permit tokens are snapshot-specific.")
        records = json.loads(pd.read_csv(io.BytesIO(raw)).to_json(orient="records"))
        rows, audit = clean(records)
        Snapshot.objects.create(digest=digest, records=records, audit=audit)
        Installation.objects.bulk_create([
            Installation(source_id=r.permit, city=r.city, issued=r.issued.date(),
                         finished=r.finished.date(), residential=r.residential, installer=r.installer,
                         cost=None if pd.isna(r.cost) else r.cost)
            for r in rows.itertuples()
        ])
        self.stdout.write(json.dumps(audit, indent=2))
