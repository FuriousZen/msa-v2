from collections import defaultdict
from datetime import timedelta

import pandas as pd

from solar.companies import COMPANIES
from solar.inputs import OPTIONAL
from solar.ml import predict
from solar.models import Release, Snapshot
from solar.releases import explain, load


def source():
    return Snapshot.objects.values_list("kind", flat=True).first() or "empty"


def adjustments(labels, values):
    grouped = defaultdict(float)
    for label, value in zip(labels, values):
        key = label.removeprefix("missingindicator_").split("_")[0]
        if key in COMPANIES:
            key = "Installer"
        key = {"Month sine": "Issue month", "Month cosine": "Issue month", "Season": "Issue month",
               "Saint Paul": "City", "Log valuation": "Valuation", "Unknown valuation": "Valuation",
               "Tilt": "Tilt angle", "Work": "Work type", "Permit": "Permit type"}.get(key, key)
        grouped[key] += float(value)
    return dict(sorted(grouped.items(), key=lambda x: -abs(x[1])))


def estimate(inputs, details=False):
    pk = Release.objects.values_list("pk", flat=True).get(active=True)
    model = load(pk)
    frame = pd.DataFrame([{**OPTIONAL, **inputs}])
    days = round(float(predict(model, frame)[0]), 1)
    kind = source()
    target = "permit closure" if kind == "public" else "completion"
    result = {"research_only": True, "dataset": kind, "target": f"{target} within 365 days",
              "days": days, "release": pk, "completion": inputs["issued"] + timedelta(days=round(days))}
    if details:
        base, values, names = explain(model, frame)
        result["base"] = base
        result["effects"] = adjustments(names, values[0])
    return result
