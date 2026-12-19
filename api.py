import os
import secrets
from datetime import date

import django
from django.db import close_old_connections
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from solar.companies import CHOICES
from solar.models import Release
from solar.releases import load
from solar.service import estimate


def authorize(authorization: str = Header(default="")):
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + os.environ["API_TOKEN"]).encode()):
        raise HTTPException(401, "Invalid token")


app = FastAPI(title="Midwest Solar Analytics", dependencies=[Depends(authorize)])


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str
    residential: bool = Field(strict=True)
    issued: date
    cost: float | None = Field(default=None, ge=.01, le=100000000, allow_inf_nan=False, strict=True)
    installer: str = CHOICES[0]

    @field_validator("issued", mode="before")
    @classmethod
    def calendar_day(cls, value):
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError("Use YYYY-MM-DD")
        parsed = date.fromisoformat(value)
        if not 2015 <= parsed.year <= date.today().year + 1:
            raise ValueError("Unsupported issue year")
        return parsed

    @field_validator("city", "installer")
    @classmethod
    def supported(cls, value, info):
        choices = CHOICES if info.field_name == "installer" else ("Minneapolis", "Saint Paul")
        if value not in choices:
            raise ValueError("Unknown choice")
        return value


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
    return {"version": r.pk, "model": r.report["winner"], "installers": CHOICES, "rows": r.report["fit_rows"]}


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
