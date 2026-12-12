# unified-iot-nms
**Unified NMS for Heterogeneous IoT Devices** — a Docker-based college prototype that collects MQTT, SNMP, and RESTCONF device data, normalizes it in PostgreSQL, manages alarm lifecycle, and visualizes live metrics in Grafana.
# Unified Multi-Protocol IoT Monitoring System (Unified IoT NMS)

A containerized monitoring platform that collects telemetry across **MQTT**, **SNMP**, and **RESTCONF**, normalizes and stores metrics and alarm states in **PostgreSQL**, and visualizes system health, device telemetry, and alarm lifecycles in **Grafana**.

**Authors:** Satrasala Yashwanth (`R23EA149`)— B.Tech CSE (AI & ML), REVA University, Bengaluru

---

## Tooling & Development Workflow
* **Ubuntu:** Primary Linux environment for managing `/home/yash5/unified-iot-nms`, validating Python syntax (`python3 -m py_compile`) and JSON files (`python3 -m json.tool`), testing endpoints with `curl`, and running Git/Docker commands.
* **VS Code:** Code editor used for writing, editing, and organizing simulator code, Dockerfiles, Compose files, Grafana provisioning/dashboard JSON, and project documentation.
* **Docker & Docker Compose:** Runs the multi-container stack (`postgres`, `mosquitto`, `restconf-simulator`, `snmp-simulator`, `collector`, `mqtt-simulator`, and `grafana`) from a single `docker-compose.yml` configuration.
* **Grafana:** Serves the **Unified IoT NMS - Enhanced** dashboard (`5s` refresh) with live panels for reporting devices, active alarms, battery gauge, MQTT/SNMP/RESTCONF time-series charts, latest device status, and alarm lifecycle tracking.

---

## Architecture & Protocols
* **MQTT (`sensor-01` via Eclipse Mosquitto):** Publishes IoT sensor telemetry (`temperature_c`, `humidity_pct`, `battery_pct`, `oper_status`) and forwards data to the collector.
* **SNMP (`router-01`):** Exposes network device metrics (`cpu_pct`, `link_state`).
* **RESTCONF (`gateway-01` via FastAPI + Uvicorn on port `8081`):** Exposes `GET /restconf/data/example-iot:gateways/gateway=gw-01/state` returning `Content-Type: application/yang-data+json` with `device_id`, `oper_status`, `cpu_pct`, and `connected_clients`.
* **PostgreSQL:** Central storage for metric records and alarm lifecycle records (`ACTIVE` / `CLEARED`, `WARNING` / `CRITICAL`).

---

## Project Structure
```text
unified-iot-nms/
├── collector/
│   ├── Dockerfile
│   ├── app.py
│   └── requirements.txt
├── grafana/
│   ├── provisioning/
│   │   ├── dashboards/
│   │   │   ├── dashboard.yml
│   │   │   └── unified-nms.json
│   │   └── datasources/
│   │       └── nms.yml
│   └── enhanced-nms.json
├── mosquitto/
│   └── mosquitto.conf
├── mqtt-simulator/
│   ├── Dockerfile
│   ├── sensor.py
│   └── sensor.py.backup
├── restconf-simulator/
│   ├── Dockerfile
│   └── app.py
├── snmp-simulator/
│   ├── Dockerfile
│   └── poll_result_simulator.py
├── docker-compose.yml
└── README.md
```

---

## Setup & Verification
1. **Validate syntax & dashboard JSON in Ubuntu:**
   ```bash
   cd /home/yash5/unified-iot-nms
   python3 -m py_compile restconf-simulator/app.py
   python3 -m json.tool grafana/enhanced-nms.json > /dev/null && echo "JSON is valid"
   ```
2. **Start the Docker Compose stack:**
   ```bash
   docker compose up -d
   docker ps
   ```
3. **Verify RESTCONF endpoint & Grafana dashboard:**
   ```bash
   curl http://localhost:8081/restconf/data/example-iot:gateways/gateway=gw-01/state
   ```
   Open Grafana (`http://localhost:3000`), load **Unified IoT NMS - Enhanced**, and verify live reporting across `sensor-01`, `router-01`, and `gateway-01` along with active alarm counts and lifecycle states.

---

## Implementation Notes & Current Scope
* **FastAPI Media Type:** Returned inside the route handler using `Response(content=json.dumps(data), media_type="application/yang-data+json")` rather than passing `media_type` to `@app.get()`.
* **Current Scope:** Uses simulated devices/endpoints and development-grade settings (no production TLS/authentication or full YANG datastore yet).
*
## Demo Screenshots

### 1. Containerized Architecture (Docker Compose Stack)
All seven services (`postgres`, `mosquitto`, `restconf-simulator`, `snmp-simulator`, `collector`, `mqtt-simulator`, and `grafana`) running together via Docker Compose:

![Docker Compose Stack]
<img width="999" height="630" alt="image" src="https://github.com/user-attachments/assets/373e7744-b31b-4f6e-9054-c1e9c8f091e0" />


### 2. Unified Grafana Dashboard (`Unified IoT NMS - Enhanced`)
Real-time multi-protocol monitoring across MQTT (`sensor-01`), SNMP (`router-01`), and RESTCONF (`gateway-01`), showing 3 active reporting devices, 3 active alarms, battery discharge gauge (`42.2%`), and live CPU/environmental time-series curves:

![Grafana Dashboard Overview]
<img width="1347" height="601" alt="image" src="https://github.com/user-attachments/assets/6ccab7d2-da68-4777-a913-3b6dbf8bac82" />


### 3. Latest Device Status & Alarm Lifecycle Tables
Per-device telemetry verification and `ACTIVE` / `CLEARED` alarm lifecycle state tracking:

![Grafana Status and Alarm Lifecycle Tables]
<img width="1339" height="588" alt="image" src="https://github.com/user-attachments/assets/88d587b5-c987-4586-9547-dcc8add70c9f" />

  
