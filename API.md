# API and Integration Documentation

This project uses HTTP REST APIs for the collector and RESTCONF simulator, MQTT for telemetry publishing, and HTTP ingestion for SNMP-style measurements.

## Base URLs

| Service | Docker network URL | Local host URL |
|---|---|---|
| Unified IoT NMS API | `http://collector:8000` | `http://localhost:8000` |
| RESTCONF-style simulator | `http://restconf-simulator:8081` | `http://localhost:8081` |
| Grafana | `http://grafana:3000` | `http://localhost:3000` |
| MQTT broker | `mosquitto:1883` | `localhost:1883` |

## Unified IoT NMS API

Interactive OpenAPI documentation is available from the collector service at:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

### Health check

`GET /health`

Example:

```bash
curl http://localhost:8000/health
```

Response:

```json
{
  "status": "ok",
  "time": "2026-12-12T12:00:00+00:00"
}
```

### Ingest a measurement

`POST /ingest`

Content type: `application/json`

Request body:

```json
{
  "device": "router-01",
  "protocol": "SNMP",
  "metric": "cpu_pct",
  "value": 72.5,
  "unit": "%"
}
```

Example:

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"device":"router-01","protocol":"SNMP","metric":"cpu_pct","value":72.5,"unit":"%"}'
```

Successful response:

```json
{
  "accepted": true
}
```

### Get latest metrics

`GET /api/metrics/latest`

Example:

```bash
curl http://localhost:8000/api/metrics/latest
```

The response contains the latest stored value for each device and metric, including timestamp, protocol, value, and unit.

### List alarms

`GET /api/alarms`

Example:

```bash
curl http://localhost:8000/api/alarms
```

### Acknowledge an alarm

`POST /api/alarms/{alarm_id}/acknowledge`

Example:

```bash
curl -X POST http://localhost:8000/api/alarms/1/acknowledge
```

The alarm is acknowledged only when it is currently in the `ACTIVE` state.

## RESTCONF-style API

`GET /restconf/data/example-iot:gateways/gateway=gw-01/state`

The RESTCONF simulator accepts the `application/yang-data+json` media type in its responses.

Example:

```bash
curl -H "Accept: application/yang-data+json" \
  http://localhost:8081/restconf/data/example-iot:gateways/gateway=gw-01/state
```

The collector polls this endpoint every 10 seconds and stores:

- `oper_status`
- `cpu_pct`
- `connected_clients`

## MQTT integration

The MQTT simulator publishes JSON telemetry to:

```text
Topic: iot/sensor-01/telemetry
```

Example payload:

```json
{
  "device": "sensor-01",
  "temperature_c": 32.1,
  "humidity_pct": 55.4,
  "battery_pct": 80.2,
  "status": "ONLINE"
}
```

The collector subscribes to:

```text
iot/+/telemetry
```

## SNMP-style integration

The SNMP simulator sends measurements to:

```text
POST http://collector:8000/ingest
```

It submits `cpu_pct` and `link_state` measurements every 8 seconds.

## Environment variables

| Variable | Used by | Default | Docker Compose value |
|---|---|---|---|
| `DATABASE_URL` | Collector | `postgresql://nms:nms@localhost:5432/nms` | `postgresql://nms:nms@postgres:5432/nms` |
| `MQTT_HOST` | Collector and MQTT simulator | `localhost` | `mosquitto` |
| `RESTCONF_URL` | Collector | Local RESTCONF simulator URL | Docker RESTCONF simulator URL |
| `COLLECTOR_URL` | SNMP simulator | `http://localhost:8000` | `http://collector:8000` |

## Authentication

The project API endpoints currently have no authentication or API-key requirement. Grafana uses configured local credentials from Docker Compose: `admin` / `admin`.

## Alarm rules

The collector creates or updates alarms from stored measurements:

- Temperature above `35 C`: `CRITICAL`
- Battery below `20%`: `WARNING`
- CPU above `85%`: `WARNING`
- Link or operational status other than `UP` or `ONLINE`: `CRITICAL`
