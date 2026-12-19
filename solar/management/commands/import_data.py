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
    def add_arguments(self, parser):
        parser.add_argument("--synthetic", action="store_true")

    @transaction.atomic
    def handle(self, **options):
        lock_edits()
        if options["synthetic"]:
            from solar.simulation import simulate
            from solar.intake import store_frame

            rows = simulate()
            self.stdout.write(json.dumps(store_frame(rows, "synthetic", len(rows)).audit))
            return
        raw = gzip.decompress(Path("fixtures/permits.csv.gz").read_bytes())
        digest = hashlib.sha256(raw).hexdigest()
        if digest != Path("fixtures/permits.sha256").read_text().split()[0]:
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
            Installation(tilt=None if pd.isna(r.tilt) else r.tilt, work_type=r.work_type,
                         permit_type=r.permit_type, mount=r.mount, source_id=r.permit, city=r.city, issued=r.issued.date(),
                         finished=r.finished.date(), residential=r.residential, installer=r.installer,
                         cost=None if pd.isna(r.cost) else r.cost)
            for r in rows.itertuples()
        ])
        self.stdout.write(json.dumps(audit, indent=2))
