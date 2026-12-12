import os
import random
import time

import requests

collector_url = os.getenv("COLLECTOR_URL", "http://localhost:8000")

while True:
    measurements = [
        {
            "device": "router-01",
            "protocol": "SNMP",
            "metric": "cpu_pct",
            "value": round(random.uniform(20, 95), 1),
            "unit": "%",
        },
        {
            "device": "router-01",
            "protocol": "SNMP",
            "metric": "link_state",
            "value": "UP" if random.random() > 0.12 else "DOWN",
        },
    ]

    for measurement in measurements:
        try:
            requests.post(
                f"{collector_url}/ingest",
                json=measurement,
                timeout=3,
            )
        except requests.RequestException as error:
            print(f"Waiting for collector: {error}", flush=True)

    time.sleep(8)
