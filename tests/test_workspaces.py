from io import BytesIO

import numpy as np
import pandas as pd
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command

from solar.inputs import features
from solar.intake import read_sheet, store_frame
from solar.ml import fit, predict, scores
from solar.models import Installation, Snapshot
from solar.repository import dataset
from solar.simulation import simulate


def test_geometry_and_unseen_category():
    frame, count = read_sheet("projects.csv", simulate(200).to_csv(index=False).encode())
    assert count == 200
    model = fit("Ridge", {"alpha": 5}, frame)
    labels = model[:-1].get_feature_names_out()
    assert "Tilt" in labels
    for prefix in ["City_", "Work_", "Season_", "Mount_", "Permit_", "Installer_"]:
        assert any(k.startswith(prefix) for k in labels)
    other = frame.iloc[:2].assign(city="Unseen", installer="New crew", tilt=[0, 90])
    assert np.isfinite(predict(model, other)).all()
    assert features(other).Tilt.tolist() == [0,90]
    with pytest.raises(ValueError, match="Tilt"):
        read_sheet("tilt.csv", simulate(2).assign(tilt=91).to_csv(index=False).encode())


@pytest.mark.django_db
def test_excel_and_isolation():
    book = BytesIO()
    rows = simulate(150)
    pd.concat([rows, rows.iloc[:1]]).rename(columns={"tilt":"Tilt Angle"}).to_excel(book, index=False)
    frame, count = read_sheet("example.xlsx", book.getvalue())
    snapshot = store_frame(frame, "private", count)
    assert snapshot.audit["duplicates_removed"] == 1
    assert len(dataset()[0]) == 150
    with pytest.raises(ValueError):
        store_frame(frame, "synthetic", count)
    assert Snapshot.objects.get().kind == "private"


@pytest.mark.django_db
def test_checked_upload(admin_client):
    rows = simulate(500)
    def file(sample):
        return SimpleUploadedFile("jobs.csv", sample.to_csv(index=False).encode())
    assert b"Preview only" in admin_client.post("/dataset/", {"sheet":file(rows)}).content
    admin_client.post("/dataset/", {"sheet":file(rows.iloc[:-1]),"confirm":"yes"})
    assert not Installation.objects.exists()
    admin_client.post("/dataset/", {"sheet":file(rows)})
    assert admin_client.post("/dataset/", {"sheet":file(rows),"confirm":"yes"}).status_code == 302
    assert Installation.objects.count() == 500
    assert b"Datasets cannot" not in admin_client.get("/dataset/").content


@pytest.mark.django_db
def test_demo_repeat():
    call_command("import_data", synthetic=True)
    call_command("import_data", synthetic=True)
    assert Installation.objects.count() == 4000
    assert Snapshot.objects.get().kind == "synthetic"


def test_minimal_and_invalid_files():
    header = b"project_id,issued,finished\n"
    entry = b"a,2018-09-12,2018-11-01\n"
    frame, count = read_sheet("jobs.csv", header + entry)
    assert count == 1 and frame.days.item() == 50
    for bad in (b"x," + entry, b"a,2262-04-10,2262-04-11\n", b"a,1700-01-01,2020-01-01\n"):
        with pytest.raises(ValueError):
            read_sheet("bad.csv", header + bad)
    with pytest.raises(ValueError, match="Conflicting"):
        read_sheet("jobs.csv", header + entry + entry.replace(b"11-01", b"11-02"))
    with pytest.raises(ValueError):
        read_sheet("jobs.xlsx", b"bad")


def test_singleton_city():
    import json

    result = scores([10], np.array([12]))
    assert result["r2"] is None
    assert result["mae"] == 2
    json.dumps(result, allow_nan=False)
