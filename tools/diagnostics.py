import numpy as np

from solar.ml import estimator, features, folds, scores, split
from solar.models import Release
from solar.repository import dataset


def run():
    frame, digest = dataset()
    release = Release.objects.get(active=True)
    report = release.report
    if digest != report["benchmark_digest"]:
        raise ValueError("Use the original benchmark rows before running diagnostics.")
    dev, _ = split(frame)
    windows = list(folds(dev))
    results = {}
    variants = {"full": [], "without tilt": ["Tilt"], "without permit details": ["Work", "Permit", "Mount"],
                "without installer": ["Installer"], "without city": ["City"],
                "without calendar": ["Issue year", "Season", "Month sine", "Month cosine"],
                "log target": [], "IQR trim": []}
    for variant, masked in variants.items():
        actual, predictions = [], []
        for train, valid in windows:
            if variant == "IQR trim":
                a, b = train.days.quantile([.25, .75])
                train = train[train.days.between(a - 1.5 * (b-a), b + 1.5 * (b-a))]
            x, v = features(train), features(valid)
            for key in masked:
                x[key] = v[key] = x[key].iat[0]
            y = np.log1p(train.days) if variant == "log target" else train.days
            model = estimator(report["winner"], report["params"]).fit(x, y)
            p = model.predict(v)
            predictions.extend(np.clip(np.expm1(p) if variant == "log target" else p, 0, 365))
            actual.extend(valid.days)
        results[variant] = scores(actual, predictions)
    return results
