import json
import os
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import httpx
import numpy as np

result = {}
body = {"city": "Madison", "residential": True, "issued": "2025-03-18", "cost": 21000, "tilt": 30, "installer": "Crew A", "mount": "Roof", "size_kw": 8, "battery": False}
with httpx.Client(base_url="http://127.0.0.1:8013", timeout=60, headers={"Authorization": "Bearer " + os.environ["API_TOKEN"]}) as client:
    def hit(_):
        start = perf_counter()
        response = client.post("/predict", json=body)
        response.raise_for_status()
        return (perf_counter()-start)*1000

    for n in range(10):
        hit(n)
    for workers in [1, 5, 10, 25, 50]:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            start = perf_counter()
            times = list(pool.map(hit, range(300)))
            wall = perf_counter()-start
            result[workers] = {"n": len(times), "p50_p95_p99_ms": np.percentile(times, [50,95,99]).tolist(),
                               "requests_per_second": len(times)/wall}
print(json.dumps(result, indent=2))
