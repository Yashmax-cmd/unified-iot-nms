import asyncio
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx
import paho.mqtt.client as mqtt
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://nms:nms@localhost:5432/nms"
)
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
RESTCONF_URL = os.getenv(
    "RESTCONF_URL",
    "http://localhost:8081/restconf/data/example-iot:gateways/gateway=gw-01/state",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS metrics (
    id BIGSERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL,
    device TEXT NOT NULL,
    protocol TEXT NOT NULL,
    metric TEXT NOT NULL,
    value_num DOUBLE PRECISION,
    value_text TEXT,
    unit TEXT
);

CREATE TABLE IF NOT EXISTS alarms (
    id BIGSERIAL PRIMARY KEY,
    fingerprint TEXT UNIQUE NOT NULL,
    device TEXT NOT NULL,
    metric TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    state TEXT NOT NULL,
    opened_at TIMESTAMPTZ NOT NULL,
    acknowledged_at TIMESTAMPTZ,
    cleared_at TIMESTAMPTZ,
    last_value TEXT
);
"""

def db():
    return psycopg.connect(DATABASE_URL)

def now():
    return datetime.now(timezone.utc)

def initialise_database():
    with db() as connection:
        connection.execute(SCHEMA)

def alarm_rule(metric, value):
    try:
        number = float(value)
    except (ValueError, TypeError):
        number = None

    if metric == "temperature_c" and number is not None and number > 35:
        return "CRITICAL", "Temperature above 35 C"

    if metric == "battery_pct" and number is not None and number < 20:
        return "WARNING", "Battery below 20%"

    if metric == "cpu_pct" and number is not None and number > 85:
        return "WARNING", "CPU above 85%"

    if metric in ("link_state", "oper_status"):
        if str(value).upper() not in ("UP", "ONLINE"):
            return "CRITICAL", "Device or link is not UP"

    return None

def store_metric(device, protocol, metric, value, unit=None):
    timestamp = now()

    try:
        numeric_value = float(value)
        text_value = None
    except (ValueError, TypeError):
        numeric_value = None
        text_value = str(value)

    fingerprint = f"{device}:{metric}"
    violation = alarm_rule(metric, value)

    with db() as connection:
        connection.execute(
            """
            INSERT INTO metrics
            (ts, device, protocol, metric, value_num, value_text, unit)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (timestamp, device, protocol, metric, numeric_value, text_value, unit),
        )

        existing = connection.execute(
            "SELECT state FROM alarms WHERE fingerprint = %s",
            (fingerprint,),
        ).fetchone()

        if violation:
            severity, message = violation

            if existing:
                connection.execute(
                    """
                    UPDATE alarms
                    SET state = 'ACTIVE',
                        severity = %s,
                        message = %s,
                        opened_at = CASE
                            WHEN state = 'CLEARED' THEN %s
                            ELSE opened_at
                        END,
                        cleared_at = NULL,
                        last_value = %s
                    WHERE fingerprint = %s
                    """,
                    (severity, message, timestamp, str(value), fingerprint),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO alarms
                    (fingerprint, device, metric, severity, message, state, opened_at, last_value)
                    VALUES (%s, %s, %s, %s, %s, 'ACTIVE', %s, %s)
                    """,
                    (fingerprint, device, metric, severity, message, timestamp, str(value)),
                )

        elif existing and existing[0] in ("ACTIVE", "ACKNOWLEDGED"):
            connection.execute(
                """
                UPDATE alarms
                SET state = 'CLEARED', cleared_at = %s, last_value = %s
                WHERE fingerprint = %s
                """,
                (timestamp, str(value), fingerprint),
            )

def mqtt_message(client, userdata, message):
    try:
        payload = json.loads(message.payload.decode())

        for metric, unit in (
            ("temperature_c", "C"),
            ("humidity_pct", "%"),
            ("battery_pct", "%"),
        ):
            if metric in payload:
                store_metric(
                    payload["device"], "MQTT", metric, payload[metric], unit
                )

        if "status" in payload:
            store_metric(
                payload["device"], "MQTT", "oper_status", payload["status"]
            )

    except Exception as error:
        print(f"MQTT data ignored: {error}", flush=True)

def start_mqtt():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = mqtt_message
    client.connect(MQTT_HOST, 1883, 60)
    client.subscribe("iot/+/telemetry")
    client.loop_start()
    return client

async def poll_restconf():
    while True:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(
                    RESTCONF_URL,
                    headers={"Accept": "application/yang-data+json"},
                )
                data = response.json()["example-iot:state"]

            store_metric(
                data["device_id"], "RESTCONF", "oper_status", data["oper_status"]
            )
            store_metric(
                data["device_id"], "RESTCONF", "cpu_pct", data["cpu_pct"], "%"
            )
            store_metric(
                data["device_id"],
                "RESTCONF",
                "connected_clients",
                data["connected_clients"],
                "clients",
            )

        except Exception as error:
            print(f"RESTCONF polling error: {error}", flush=True)

        await asyncio.sleep(10)

class Measurement(BaseModel):
    device: str
    protocol: str
    metric: str
    value: str | int | float
    unit: str | None = None

@asynccontextmanager
async def lifespan(app):
    initialise_database()
    mqtt_client = start_mqtt()
    restconf_task = asyncio.create_task(poll_restconf())

    yield

    restconf_task.cancel()
    mqtt_client.loop_stop()

app = FastAPI(
    title="Unified IoT NMS API",
    description="Normalizes MQTT, SNMP, and RESTCONF measurements.",
    lifespan=lifespan,
)

@app.get("/health")
def health():
    return {"status": "ok", "time": now()}

@app.post("/ingest", status_code=202)
def ingest(measurement: Measurement):
    store_metric(
        measurement.device,
        measurement.protocol.upper(),
        measurement.metric,
        measurement.value,
        measurement.unit,
    )
    return {"accepted": True}

@app.get("/api/metrics/latest")
def latest_metrics():
    with db() as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT ON (device, metric)
                ts, device, protocol, metric,
                COALESCE(value_num::text, value_text) AS value,
                unit
            FROM metrics
            ORDER BY device, metric, ts DESC
            """
        ).fetchall()

    keys = ["timestamp", "device", "protocol", "metric", "value", "unit"]
    return [dict(zip(keys, row)) for row in rows]

@app.get("/api/alarms")
def list_alarms():
    with db() as connection:
        rows = connection.execute(
            """
            SELECT id, device, metric, severity, message, state,
                   opened_at, acknowledged_at, cleared_at, last_value
            FROM alarms
            ORDER BY opened_at DESC
            """
        ).fetchall()

    keys = [
        "id", "device", "metric", "severity", "message",
        "state", "opened_at", "acknowledged_at",
        "cleared_at", "last_value",
    ]
    return [dict(zip(keys, row)) for row in rows]

@app.post("/api/alarms/{alarm_id}/acknowledge")
def acknowledge_alarm(alarm_id: int):
    with db() as connection:
        changed = connection.execute(
            """
            UPDATE alarms
            SET state = 'ACKNOWLEDGED', acknowledged_at = %s
            WHERE id = %s AND state = 'ACTIVE'
            """,
            (now(), alarm_id),
        ).rowcount

    if not changed:
        raise HTTPException(status_code=404, detail="Active alarm not found")

    return {"state": "ACKNOWLEDGED"}
