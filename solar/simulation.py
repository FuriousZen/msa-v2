import numpy as np
import pandas as pd


def simulate(n=4000, seed=42):
    rng = np.random.default_rng(seed)
    issued = pd.Timestamp("2015-01-01") + pd.to_timedelta(rng.integers(0, 3653, n), unit="D")
    home = rng.random(n) < .85
    size = np.round(np.clip(rng.lognormal(np.where(home, 2.1, 3.6), .48), 2, 180), 1)
    ground = rng.random(n) < np.where(home, .12, .38)
    battery = rng.random(n) < .25
    city = rng.integers(0, 5, n)
    team = rng.integers(0, 4, n)
    winter = issued.month.isin([11, 12, 1, 2])
    cost = size * rng.uniform(2200, 3200, n) + ground * 4000 + battery * 11000
    queue = np.array([7, 14, 21, 28, 35])[city] + np.array([7, 14, 21, 28])[team]
    work = 5 + np.ceil(size / 3) + ground * 14 + battery * 12 + (~home) * 21
    delay = winter * (14 + ground * 14) + (size > 25) * 14
    days = np.maximum(1, np.rint(queue + work + delay + rng.normal(0, 8, n))).astype(int)
    tilt = np.where(ground, rng.integers(20, 46, n), rng.choice([10, 15, 20, 25, 30, 35, 40], n))
    work = rng.choice(["New", "Alteration", "Addition"], n, p=[.25, .65, .10])
    permit = rng.choice(["Building", "Electrical"], n)
    return pd.DataFrame({
        "tilt": tilt, "work_type": work, "permit_type": permit,
        "project_id": [f"SIM-{i:05}" for i in range(n)],
        "issued": issued, "finished": issued + pd.to_timedelta(days, unit="D"),
        "city": np.array(["Madison", "Green Bay", "Eau Claire", "Milwaukee", "La Crosse"])[city],
        "installer": np.array(["Crew A", "Crew B", "Crew C", "Crew D"])[team],
        "residential": home, "cost": cost.round(2), "size_kw": size,
        "mount": np.where(ground, "Ground", "Roof"), "battery": battery,
    })
