
import numpy as np
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from solar.repository import dataset, lock_edits
from solar.ml import BUDGET, baseline, fit, folds, predict, scores, split
from solar.models import Release, Snapshot
from solar.releases import explain, publish


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--restore", type=int)

    def handle(self, restore=None, **kwargs):
        if restore:
            with transaction.atomic():
                lock_edits()
                Release.objects.filter(active=True).update(active=False)
                if not Release.objects.filter(pk=restore).update(active=True):
                    raise CommandError("Unknown release")
            return
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(84108)")
            if not cursor.fetchone()[0]:
                raise CommandError("Training already running in this workspace.")
            try:
                self.train()
            finally:
                cursor.execute("SELECT pg_advisory_unlock(84108)")

    def train(self):
        if Release.objects.exists():
            raise CommandError("A benchmark already exists. Refit in the application or restore a release.")
        from solar.search import search

        frame, digest = dataset()
        dev, test = split(frame)
        windows = list(folds(dev))
        kind = Snapshot.objects.get().kind
        results = search(windows, digest, kind)
        winner = max(["Linear", *BUDGET], key=lambda k: results[k]["r2"])
        params = results[winner].get("params", {})
        model = fit(winner, params, dev)
        pred = predict(model, test)
        summary = scores(test.days, pred)
        sample = test.assign(estimate=pred)
        by_city = {city: {"n": len(g), **scores(g.days, g.estimate)} for city, g in sample.groupby("city")}
        _, values, labels = explain(model, test)
        importance = dict(zip(labels, np.abs(values).mean(axis=0).astype(float).tolist()))
        report = {
            "kind": kind, "winner": winner, "params": params, "cv": results, "holdout": summary, "cities": by_city,
            "importance": importance, "development": len(dev), "test": len(test),
            "start": str(test.issued.min().date()), "benchmark_digest": digest,
            "references": {k: scores(test.days, baseline(k, dev, test)) for k in ["Mean", "Median", "Group"]},
            "predictions": sample[["city", "days", "estimate"]].to_dict("records"),
        }
        release = publish(frame, digest, report)
        self.stdout.write(f"Release {release.pk} | {winner} | {summary}")
