import pandas as pd
import pytest

from solar.inputs import prepare
from solar.ml import folds, split, validate


def test_synthetic_in_memory():
    dates = pd.date_range("2015-01-01", periods=300, freq="10D")
    records = pd.DataFrame({
        "city": "Minneapolis", "issued": dates, "finished": dates + pd.to_timedelta([20, 40]*150, unit="D"),
        "cost": [10000, 20000]*150, "installer": "Example", "residential": True,
    })
    frame = prepare(records.iloc[::-1])
    development, holdout = split(frame)
    assert validate("Linear", {}, list(folds(development)))["r2"] > .99
    assert len(holdout) == 60
    with pytest.raises(ValueError):
        prepare(records.assign(finished=dates-pd.Timedelta(days=1)))
