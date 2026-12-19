import os
import secrets
from datetime import date

import django
from django.db import close_old_connections
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from solar.models import Release
from solar.releases import load
from solar.service import estimate, source


def authorize(authorization: str = Header(default="")):
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + os.environ["API_TOKEN"]).encode()):
        raise HTTPException(401, "Invalid token")


app = FastAPI(title="Midwest Solar Analytics", dependencies=[Depends(authorize)])


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str = Field(default="Unknown", min_length=1, max_length=80)
    residential: bool | None = Field(default=None, strict=True)
    battery: bool | None = Field(default=None, strict=True)
    tilt: float | None = Field(default=None, ge=0, le=90, allow_inf_nan=False, strict=True)
    size_kw: float | None = Field(default=None, ge=.01, le=100000, allow_inf_nan=False, strict=True)
    mount: str = Field(default="Unknown", min_length=1, max_length=40)
    work_type: str = Field(default="Unknown", min_length=1, max_length=40)
    permit_type: str = Field(default="Unknown", min_length=1, max_length=40)
    issued: date
    cost: float | None = Field(default=None, ge=.01, le=100000000, allow_inf_nan=False, strict=True)
    installer: str = Field(default="Other / unknown", min_length=1, max_length=100)

    @field_validator("issued", mode="before")
    @classmethod
    def calendar_day(cls, value):
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError("Use YYYY-MM-DD")
        parsed = date.fromisoformat(value)
        if not 1900 <= parsed.year <= date.today().year + 1:
            raise ValueError("Unsupported issue year")
        return parsed

@app.get("/health")
def health():
    return {"status": "ok"}


def current():
    try:
        return Release.objects.defer("artifact").get(active=True)
    except Release.DoesNotExist:
        raise HTTPException(503, "No active model")
    finally:
        close_old_connections()


@app.get("/ready")
def ready():
    try:
        load(current().pk)
        return {"ready": True}
    finally:
        close_old_connections()


@app.get("/metadata")
def metadata():
    r = current()
    return {"version": r.pk, "model": r.report["winner"], "dataset": r.report.get("kind", "public"), "rows": r.report["fit_rows"]}


def serve(item, details):
    try:
        return estimate(item.model_dump(), details)
    except Release.DoesNotExist:
        raise HTTPException(503, "No active model")
    finally:
        close_old_connections()


@app.post("/predict")
def predict(item: Project):
    return serve(item, False)


@app.post("/explain")
def explain(item: Project):
    return serve(item, True)
