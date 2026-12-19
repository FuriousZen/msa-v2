import numpy as np
import pandas as pd

from solar.companies import COMPANIES

CITIES = ("Minneapolis", "Saint Paul")
OPTIONAL = {"tilt": None, "work_type": "Unknown", "permit_type": "Unknown", "city": "Unknown", "installer": "Other / unknown", "mount": "Unknown",
            "cost": None, "size_kw": None, "battery": None, "residential": None}
CATEGORIES = ["Work", "Permit", "Season", "City", "Installer", "Mount", "Property", "Battery"]
NUMERIC = ["Tilt", "Log valuation", "Capacity", "Month sine", "Month cosine", "Issue year"]


def prepare(records):
    frame = pd.DataFrame(records).copy()
    if frame.empty or not {"issued", "finished"} <= set(frame):
        raise ValueError("Supply completed records with issue and completion dates.")
    for key in ("issued", "finished"):
        frame[key] = pd.to_datetime(frame[key], errors="raise")
    frame["days"] = (frame.finished - frame.issued).dt.days
    if not frame.days.between(0, 365).all():
        raise ValueError("Expected closures within one year")
    for key, default in OPTIONAL.items():
        if key not in frame:
            frame[key] = default
    frame["tilt"] = pd.to_numeric(frame.tilt)
    if not frame.tilt.dropna().between(0, 90).all():
        raise ValueError("Tilt must be between 0 and 90 degrees.")
    for key, limit in (("cost", 100000000), ("size_kw", 100000)):
        frame[key] = pd.to_numeric(frame[key])
        if not frame[key].dropna().between(.01, limit).all():
            raise ValueError("Invalid " + key)
    return frame.sort_values("issued", kind="stable").reset_index(drop=True)


def features(frame, legacy=False):
    if legacy:
        return legacy_features(frame)
    date = pd.to_datetime(frame.issued)
    angle = (date.dt.month - 1) * np.pi / 6
    return pd.DataFrame({
        "Tilt": frame.tilt.astype(float),
        "Work": frame.work_type.fillna("Unknown"),
        "Permit": frame.permit_type.fillna("Unknown"),
        "Season": (date.dt.month % 12 // 3).map(dict(enumerate(["Winter", "Spring", "Summer", "Fall"]))),
        "City": frame.city.fillna("Unknown"),
        "Installer": frame.installer.fillna("Other / unknown"),
        "Mount": frame.mount.fillna("Unknown"),
        "Property": frame.residential.map({True: "Residential", False: "Commercial"}).fillna("Unknown"),
        "Battery": frame.battery.map({True: "Yes", False: "No"}).fillna("Unknown"),
        "Log valuation": np.log1p(frame.cost.astype(float)),
        "Capacity": frame.size_kw.astype(float),
        "Month sine": np.sin(angle), "Month cosine": np.cos(angle), "Issue year": date.dt.year - 2020,
    })


def legacy_features(frame):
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


