from urllib.parse import quote

import mlflow
import optuna
from django.conf import settings
from django.db import connection
from mlflow.tracking import MlflowClient

from solar.ml import BUDGET, SEED, validate


def storage(schema):
    db = settings.DATABASES["default"]
    with connection.cursor() as cursor:
        cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    return (f"postgresql+psycopg://msa:{quote(db['PASSWORD'], safe='')}@{db['HOST']}:{db['PORT']}/{db['NAME']}"
            f"?options=-csearch_path%3D{schema}")


def suggest(name, t):
    if name == "Ridge":
        return {"alpha": t.suggest_float("alpha", .01, 10000, log=True)}
    p = {"max_depth": t.suggest_int("max_depth", 1, 8),
         "n_estimators": t.suggest_int("n_estimators", 25, 150, step=25)}
    if name != "XGBoost":
        p["min_samples_leaf"] = t.suggest_int("min_samples_leaf", 2, 80)
    if name == "Forest":
        p["max_features"] = t.suggest_float("max_features", .4, 1)
    else:
        p["learning_rate"] = t.suggest_float("learning_rate", .01, .25, log=True)
        p["subsample"] = t.suggest_float("subsample", .55, 1)
    if name == "XGBoost":
        for key in ("min_child_weight", "reg_alpha", "reg_lambda"):
            p[key] = t.suggest_float(key, .01, 100, log=True)
        p["colsample_bytree"] = t.suggest_float("colsample_bytree", .5, 1)
    return p


def search(windows, digest, kind):
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    store = optuna.storages.RDBStorage(storage("tuning"))
    mlflow.set_tracking_uri(storage("tracking"))
    experiment = mlflow.set_experiment("Installation duration")
    client = MlflowClient()
    results = {}

    def evaluate(name, params, number):
        result = validate(name, params, windows)
        run = client.create_run(experiment.experiment_id, tags={"kind": kind, "snapshot": digest, "family": name, "trial": str(number)})
        client.log_batch(run.info.run_id,
            metrics=[mlflow.entities.Metric(k, v, run.info.start_time, 0) for k, v in result.items() if k != "folds"],
            params=[mlflow.entities.Param(k, str(v)) for k, v in params.items()])
        client.set_terminated(run.info.run_id)
        return result

    for name in ["Mean", "Median", "Group", "Linear", "XGBoost"]:
        results[name + (" default" if name == "XGBoost" else "")] = evaluate(name, {}, "reference")
    for name, budget in BUDGET.items():
        study = optuna.create_study(study_name=f"v2-{kind}-{digest}-{name}", storage=store, direction="maximize",
                                    sampler=optuna.samplers.TPESampler(seed=SEED), load_if_exists=True)

        def objective(trial):
            result = evaluate(name, suggest(name, trial), trial.number)
            trial.set_user_attr("metrics", result)
            return result["r2"]

        done = len(study.get_trials(states=(optuna.trial.TrialState.COMPLETE,)))
        study.optimize(objective, n_trials=max(0, budget - done))
        best = study.best_trial
        results[name] = {**best.user_attrs["metrics"], "params": best.params, "trial": best.number}
        print(name, best.value, flush=True)
    return results
