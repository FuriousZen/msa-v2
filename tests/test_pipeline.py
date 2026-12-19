import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from solar.forms import RecordForm
from solar.repository import dataset
from solar.ml import features, folds, scores, split
from solar.models import Installation, Prediction, Release, Snapshot
from solar.releases import publish

pytestmark = pytest.mark.django_db
project = dict(city="Saint Paul", issued="2023-02-14", installer="Other / unknown", cost="9842", residential="yes")


@pytest.fixture
def data():
    call_command("import_data")
    return dataset()


def test_audit(data):
    call_command("import_data")
    frame, digest = data
    assert len(frame) == Installation.objects.count() == 3500
    assert frame.days.between(0, 365).all()
    assert digest == json.loads(Path("reports/benchmark.json").read_text())["benchmark_digest"]
    audit = Snapshot.objects.get().audit
    assert sum(v for k,v in audit.items() if k not in ("initial", "flags")) == audit["initial"]


def test_features_and_time(data):
    frame, _ = data
    dev, test = split(frame)
    assert (dev.issued.max()+pd.Timedelta(days=365)) < test.issued.min()
    windows = list(folds(dev))
    assert len(windows) == 5
    for train, valid in windows:
        assert train.finished.max() < valid.issued.min()
        assert train.issued.max()+pd.Timedelta(days=365) < valid.issued.min()
    pd.testing.assert_frame_equal(features(dev), features(dev.assign(days=99, finished=None)))


def test_metrics():
    report = json.loads(Path("reports/benchmark.json").read_text())
    test = pd.DataFrame(report["predictions"])
    assert scores(test.days, test.estimate) == pytest.approx(report["holdout"])


@pytest.mark.parametrize("finished", ["2023-01-01", "2025-02-14", "not a date"])
def test_exclusions(finished):
    assert not RecordForm(dict(project, finished=finished)).is_valid()


def test_staff_flow_and_rollback(data, admin_client):
    frame, digest = data
    original = publish(frame, digest, {"winner":"Ridge", "params":{"alpha":10}, "holdout":{"mae":50}})
    assert admin_client.post("/records/", dict(project, finished="2023-05-12")).status_code == 302
    item = Installation.objects.get(source_id=None)
    assert admin_client.post("/change/", {"action":"fit"}).status_code == 302
    assert Release.objects.get(active=True).report["fit_rows"] == 3501
    assert admin_client.post("/change/", {"action":"fit"}).status_code == 400
    for action, status in [("remove", False), ("restore", True)]:
        assert admin_client.post("/change/", {"action":action, "id":item.pk}).status_code == 302
        item.refresh_from_db()
        assert item.active == status
        if not status:
            assert not RecordForm(dict(project, finished="2023-05-12")).is_valid()
    response = admin_client.post("/", project, follow=True)
    assert b"Estimated permit duration" in response.content
    assert Prediction.objects.count() == 1
    call_command("train_models", restore=original.pk)
    with pytest.raises(CommandError):
        call_command("train_models", restore=999999)
    assert Release.objects.get(active=True) == original


def test_permissions(client, django_user_model):
    client.force_login(django_user_model.objects.create_user("reader"))
    assert client.post("/change/", {"action":"fit"}).status_code == 302
    assert client.get("/records/").status_code == 302
    assert client.get("/history/").status_code == 200


def test_shared_estimate(data):
    from solar.service import estimate

    frame, digest = data
    publish(frame, digest, {"winner":"Forest", "params":{"n_estimators":5}})
    row = {**project, "residential":True, "issued":pd.Timestamp("2023-02-14").date(), "cost":None}
    result = estimate(row, True)
    assert np.isclose(result["days"], result["base"]+sum(result["effects"].values()), atol=.051)
    assert estimate(row)["days"] == result["days"]


@pytest.mark.django_db(transaction=True)
def test_research_api_and_export(monkeypatch):
    import os
    from fastapi.testclient import TestClient
    from api import app
    from solar.search import storage
    from django.db import connection

    assert os.access("reports/benchmark.json", os.W_OK)
    assert f"/{connection.settings_dict['NAME']}?" in storage("tracking")
    call_command("import_data")
    frame, digest = dataset()
    publish(frame, digest, {"winner":"Ridge", "params":{"alpha":10}, "holdout":{"mae":50}})
    monkeypatch.setenv("API_TOKEN", "test")
    client = TestClient(app, headers={"Authorization":"Bearer test"})
    inputs = {**project, "cost": 9000, "residential": True}
    simple = client.post("/predict", json=inputs).json()
    detailed = client.post("/explain", json=inputs).json()
    assert simple["research_only"] and simple["days"] == detailed["days"]
