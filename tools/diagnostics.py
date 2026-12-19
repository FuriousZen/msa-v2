import json
from pathlib import Path

import numpy as np
import pandas as pd

from solar.repository import dataset
from solar.ml import estimator, features, folds, scores, split
from solar.models import Snapshot


def run():
    frame, _ = dataset()
    dev, _ = split(frame)
    results = json.loads(Path("reports/with_installer.json").read_text())
    name = max(["Forest", "Boosting", "XGBoost", "Ridge", "Linear"], key=lambda n: results[n]["r2"])
    params = results[name].get("params", {})
    comparisons = {}
    for variant in ["full", "basic", "no calendar", "no installer", "no city", "no trend", "log target", "IQR trim"]:
        actual, predictions = [], []
        for train, valid in folds(dev):
            if variant == "IQR trim":
                a, b = train.days.quantile([.25, .75])
                train = train[train.days.between(a - 1.5 * (b-a), b + 1.5 * (b-a))]
            x, v = features(train), features(valid)
            columns = {
                "basic": x.columns[1:4], "no calendar": x.columns.delete([4, 5, 6]),
                "no installer": x.columns[:7], "no city": x.columns[1:], "no trend": x.columns.delete(6),
            }.get(variant, x.columns)
            y = np.log1p(train.days) if variant == "log target" else train.days
            model = estimator(name, params).fit(x[columns], y)
            p = model.predict(v[columns])
            predictions.extend(np.clip(np.expm1(p) if variant == "log target" else p, 0, 365))
            actual.extend(valid.days)
        comparisons[variant] = scores(actual, predictions)
    report = {"audit": Snapshot.objects.get().audit, "development_summary": dev.groupby("city").days.describe().to_dict("index"),
              "variants": comparisons, "model": name, "missing_cost": int(dev.cost.isna().sum()),
              "correlation": float(pd.Series(dev.days).corr(np.log1p(dev.cost)))}
    Path("reports/diagnostics.json").write_text(json.dumps(report, indent=2))
    print({k: round(v["r2"], 4) for k,v in comparisons.items()})
