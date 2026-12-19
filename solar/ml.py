import hashlib
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from solar.models import Installation
from solar.companies import COMPANIES

SEED = 42
BUDGET = {"Ridge": 25, "Forest": 75, "Boosting": 100, "XGBoost": 200}


def dataset():
    rows = list(Installation.objects.filter(active=True).order_by("issued", "id").values(
        "city", "residential", "issued", "finished", "cost", "installer"
    ))
    digest = hashlib.sha256(json.dumps(rows, default=str).encode()).hexdigest()
    frame = pd.DataFrame(rows)
    for col in ["issued", "finished"]:
        frame[col] = pd.to_datetime(frame[col])
    frame["days"] = (frame.finished - frame.issued).dt.days
    return frame, digest


def features(frame):
    date = pd.to_datetime(frame.issued)
    angle = (date.dt.month - 1) * np.pi / 6
    cost = frame.cost.astype(float)
    return pd.DataFrame({
        "Saint Paul": frame.city.eq("Saint Paul").astype(float),
        "Residential": frame.residential.astype(float),
        "Log valuation": np.log1p(cost),
        "Unknown valuation": cost.isna().astype(float),
        "Month sine": np.sin(angle),
        "Month cosine": np.cos(angle),
        "Issue year": date.dt.year - 2020,
        **{name: frame.installer.eq(name).astype(float) for name in COMPANIES},
    })


def split(frame):
    cutoff = frame.issued.iloc[int(len(frame) * .8)]
    dev = frame[frame.issued + pd.Timedelta(days=365) < cutoff]
    return dev, frame[frame.issued >= cutoff]


def folds(dev):
    cuts = dev.issued.iloc[np.linspace(int(len(dev) * .4), len(dev), 6, endpoint=True)[:-1].astype(int)].tolist()
    cuts.append(dev.issued.max() + pd.Timedelta(days=1))
    for start, end in zip(cuts, cuts[1:]):
        train = dev[dev.issued + pd.Timedelta(days=365) < start]
        valid = dev[(dev.issued >= start) & (dev.issued < end)]
        if train.empty or len(valid) < 2:
            raise ValueError("Insufficient dated records for temporal validation")
        yield train, valid


def estimator(name, params):
    options = {
        "Linear": LinearRegression,
        "Ridge": Ridge,
        "Forest": RandomForestRegressor,
        "Boosting": GradientBoostingRegressor,
        "XGBoost": XGBRegressor,
    }
    fixed = {} if name in ("Linear", "Ridge") else {"random_state": SEED}
    if name in ("Forest", "XGBoost"):
        fixed["n_jobs"] = 1
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                         StandardScaler(), options[name](**fixed, **params))


def fit(name, params, frame):
    model = estimator(name, params)
    model.fit(features(frame), frame.days)
    return model


def predict(model, frame):
    return np.clip(model.predict(features(frame)), 0, 365)


def scores(y, pred):
    return {
        "r2": float(r2_score(y, pred)), "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(root_mean_squared_error(y, pred)), "median_ae": float(median_absolute_error(y, pred)),
        "bias": float(np.mean(pred - np.asarray(y))),
    }


def baseline(name, train, valid):
    if name == "Group":
        medians = train.groupby(["city", "residential"]).days.median()
        return np.array([medians.get(key, train.days.median()) for key in zip(valid.city, valid.residential)])
    return np.full(len(valid), train.days.mean() if name == "Mean" else train.days.median())


def validate(name, params, windows):
    actual, predictions, diagnostics = [], [], []
    for train, valid in windows:
        if name in ("Mean", "Median", "Group"):
            p = baseline(name, train, valid)
            training = baseline(name, train, train)
        else:
            model = fit(name, params, train)
            p = predict(model, valid)
            training = predict(model, train)
        diagnostics.append({"start": str(valid.issued.min().date()), "n": len(valid), "train_n": len(train),
                            "train_r2": float(r2_score(train.days, training)), **scores(valid.days, p)})
        actual.extend(valid.days)
        predictions.extend(p)
    return {**scores(actual, predictions), "folds": diagnostics}
