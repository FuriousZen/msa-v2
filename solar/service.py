from datetime import timedelta

import pandas as pd

from solar.companies import COMPANIES
from solar.ml import predict
from solar.models import Release
from solar.releases import explain, load


def estimate(inputs, details=False):
    pk = Release.objects.values_list("pk", flat=True).get(active=True)
    model = load(pk)
    frame = pd.DataFrame([inputs])
    days = round(float(predict(model, frame)[0]), 1)
    result = {"research_only": True, "target": "permit closure within 365 days", "days": days, "release": pk, "completion": inputs["issued"] + timedelta(days=round(days))}
    if details:
        base, values, names = explain(model, frame)
        result["base"] = base
        effects = dict(zip(names, values[0].astype(float).tolist()))
        grouped = {
            "City": effects["Saint Paul"],
            "Property type": effects["Residential"],
            "Valuation": effects["Log valuation"] + effects["Unknown valuation"],
            "Issue month": effects["Month sine"] + effects["Month cosine"],
            "Issue year": effects["Issue year"],
            "Installer": sum(effects[k] for k in COMPANIES),
        }
        result["effects"] = dict(sorted(grouped.items(), key=lambda x: -abs(x[1])))
    return result
