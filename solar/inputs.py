import pandas as pd
import numpy as np

from solar.companies import CHOICES, COMPANIES

CITIES = ("Minneapolis", "Saint Paul")


def prepare(records):
    frame = pd.DataFrame(records).copy()
    required = {"city", "issued", "finished", "cost", "residential", "installer"}
    if frame.empty or required - set(frame):
        raise ValueError("Supply completed records with all six fields")
    for key in ("issued", "finished"):
        frame[key] = pd.to_datetime(frame[key], errors="raise")
    frame["days"] = (frame.finished - frame.issued).dt.days
    if not frame.days.between(0, 365).all():
        raise ValueError("Expected closures within one year")
    if not frame.city.isin(CITIES).all() or not frame.residential.isin([True, False]).all():
        raise ValueError("Unsupported city or property type")
    frame["installer"] = frame.installer.where(frame.installer.isin(CHOICES), CHOICES[0])
    frame["cost"] = pd.to_numeric(frame.cost)
    if not frame.cost.dropna().between(.01, 100000000).all():
        raise ValueError("Invalid valuation")
    return frame.sort_values("issued", kind="stable").reset_index(drop=True)


def features(frame):
    date = pd.to_datetime(frame.issued)
    angle = (date.dt.month - 1) * np.pi / 6
    cost = frame.cost.astype(float)
    return pd.DataFrame({
        **{city: frame.city.eq(city).astype(float) for city in CITIES[1:]},
        "Residential": frame.residential.astype(float),
        "Log valuation": np.log1p(cost),
        "Unknown valuation": cost.isna().astype(float),
        "Month sine": np.sin(angle),
        "Month cosine": np.cos(angle),
        "Issue year": date.dt.year - 2020,
        **{name: frame.installer.eq(name).astype(float) for name in COMPANIES},
    })


