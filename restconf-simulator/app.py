import random
import json
from fastapi import FastAPI, Response

app = FastAPI(title="RESTCONF-style IoT Gateway Simulator")


@app.get("/restconf/data/example-iot:gateways/gateway=gw-01/state")
def gateway_state():
    data = {
        "example-iot:state": {
            "device_id": "gateway-01",
            "oper_status": "UP",
            "cpu_pct": round(random.uniform(25, 92), 1),
            "connected_clients": random.randint(8, 24),
        }
    }

    return Response(
        content=json.dumps(data),
        media_type="application/yang-data+json",
    )
