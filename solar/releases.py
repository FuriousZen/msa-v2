from functools import lru_cache
from io import BytesIO

import joblib
import numpy as np
from django.db import transaction

from solar.ml import dataset, features, fit
from solar.models import Installation, Release


def explain(model, frame):
    import shap

    x = features(frame)
    z = model[:-1].transform(x)
    reg = model[-1]
    if hasattr(reg, "coef_"):
        values = z * reg.coef_
        base = float(reg.intercept_)
    else:
        tree = shap.TreeExplainer(reg)
        values = tree.shap_values(z)
        base = float(np.asarray(tree.expected_value).item())
    return base, values, list(x.columns)


@lru_cache(maxsize=2)
def load(pk):
    return joblib.load(BytesIO(Release.objects.only("artifact").get(pk=pk).artifact))


def publish(frame, digest, report, expected=None):
    model = fit(report["winner"], report["params"], frame)
    buffer = BytesIO()
    joblib.dump(model, buffer, compress=3)
    report["fit_rows"] = len(frame)
    with transaction.atomic():
        list(Installation.objects.select_for_update().values_list("id", flat=True))
        current = Release.objects.select_for_update().filter(active=True).first()
        if dataset()[1] != digest or (current and current.pk != expected):
            raise ValueError("Data or active model changed. Refresh before fitting again.")
        Release.objects.filter(active=True).update(active=False)
        return Release.objects.create(report=report, artifact=buffer.getvalue(), fingerprint=digest, active=True)


def refit():
    previous = Release.objects.get(active=True)
    frame, digest = dataset()
    if len(frame) < 100 or frame.city.nunique() != 2:
        raise ValueError("Keep at least 100 records and both cities.")
    if previous.fingerprint == digest:
        raise ValueError("This version already uses the current records.")
    report = {**previous.report, "refit": True}
    return publish(frame, digest, report, previous.pk)
