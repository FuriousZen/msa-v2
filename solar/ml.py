import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from solar.inputs import CATEGORIES, NUMERIC, features

SEED = 42
BUDGET = {"Ridge": 25, "Forest": 75, "Boosting": 100, "XGBoost": 200}


def split(frame):
    if len(frame) < 100 or frame.days.nunique() < 2:
        raise ValueError("Supply at least 100 completed projects with varying durations.")
    cutoff = frame.issued.iloc[int(len(frame) * .8)]
    dev = frame[frame.issued + pd.Timedelta(days=365) < cutoff]
    return dev, frame[frame.issued >= cutoff]


def folds(dev):
    if len(dev) < 50:
        raise ValueError("The first 80% needs more history after the one-year gap.")
    cuts = dev.issued.iloc[np.linspace(int(len(dev) * .4), len(dev), 6, endpoint=True)[:-1].astype(int)].tolist()
    cuts.append(dev.issued.max() + pd.Timedelta(days=1))
    for start, end in zip(cuts, cuts[1:]):
        train = dev[dev.issued + pd.Timedelta(days=365) < start]
        valid = dev[(dev.issued >= start) & (dev.issued < end)]
        if len(train) < 2 or len(valid) < 2:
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
    transform = ColumnTransformer([
        ("numeric", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True), NUMERIC),
        ("category", OneHotEncoder(handle_unknown="ignore", min_frequency=5, max_categories=32,
                                  sparse_output=False), CATEGORIES),
    ], verbose_feature_names_out=False)
    return make_pipeline(transform, StandardScaler(), options[name](**fixed, **params))


def fit(name, params, frame):
    model = estimator(name, params)
    model.fit(features(frame), frame.days)
    return model


def model_inputs(model, frame):
    return features(frame, legacy=not isinstance(model[0], ColumnTransformer))


def predict(model, frame):
    return np.clip(model.predict(model_inputs(model, frame)), 0, 365)


def scores(y, pred):
    return {
        "r2": float(r2_score(y, pred)) if len(y) > 1 else None, "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(root_mean_squared_error(y, pred)), "median_ae": float(median_absolute_error(y, pred)),
        "bias": float(np.mean(pred - np.asarray(y))),
    }


def baseline(name, train, valid):
    if name == "Group":
        medians = train.groupby(["city", "residential"], dropna=False).days.median()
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
