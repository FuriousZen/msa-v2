from functools import lru_cache
from io import BytesIO

import joblib
import numpy as np
from django.db import transaction

from solar.repository import dataset, lock_edits
from solar.ml import model_inputs, fit
from solar.models import Release


def explain(model, frame):
    import shap

    x = model_inputs(model, frame)
    z = model[:-1].transform(x)
    reg = model[-1]
    if hasattr(reg, "coef_"):
        values = z * reg.coef_
        base = float(reg.intercept_)
    else:
        tree = shap.TreeExplainer(reg)
        values = tree.shap_values(z)
        base = float(np.asarray(tree.expected_value).item())
    return base, values, list(model[:-1].get_feature_names_out())


@lru_cache(maxsize=2)
def load(pk):
    return joblib.load(BytesIO(Release.objects.only("artifact").get(pk=pk).artifact))


def publish(frame, digest, report, expected=None):
    model = fit(report["winner"], report["params"], frame)
    buffer = BytesIO()
    joblib.dump(model, buffer, compress=3)
    report["fit_rows"] = len(frame)
    with transaction.atomic():
        lock_edits()
        current = Release.objects.select_for_update().filter(active=True).first()
        if dataset()[1] != digest or (current and current.pk != expected):
            raise ValueError("Data or active model changed. Refresh before fitting again.")
        Release.objects.filter(active=True).update(active=False)
        return Release.objects.create(report=report, artifact=buffer.getvalue(), fingerprint=digest, active=True)


def refit():
    previous = Release.objects.get(active=True)
    frame, digest = dataset()
    if len(frame) < 100 or frame.days.nunique() < 2:
        raise ValueError("Keep at least 100 records with varying durations.")
    if previous.fingerprint == digest:
        raise ValueError("This version already uses the current records.")
    report = {**previous.report, "refit": True}
    return publish(frame, digest, report, previous.pk)
