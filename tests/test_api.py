from fastapi.testclient import TestClient

from api import app


def test_api(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "test")
    client = TestClient(app)
    assert client.get("/health").status_code == 401
    client.headers["Authorization"] = "Bearer test"
    assert client.get("/health").status_code == 200
    for value in ({"city":""}, {"tilt":91}, {"tilt":-1}, {"cost":-1}, {"cost":.001}, {"issued":"2100-01-01"}, {"finished":"2020-01-01"}):
        assert client.post("/predict",json={"city":"Saint Paul","issued":"2024-01-02","residential":True,**value}).status_code == 422
