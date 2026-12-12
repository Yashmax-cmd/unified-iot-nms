import json
import os
import random
import time

import paho.mqtt.publish as publish

mqtt_host = os.getenv("MQTT_HOST", "localhost")

temperature = 30.0
humidity = 60.0
battery = 95.0

def limit(value, minimum, maximum):
    return max(minimum, min(maximum, value))

while True:
    # Normal smooth value movement
    temperature += random.uniform(-0.7, 0.7)
    humidity += random.uniform(-2.0, 2.0)
    battery += random.uniform(-1.0, 0.3)

    # Rare temperature spike for alarm demonstration
    if random.random() < 0.05:
        temperature += random.uniform(2.5, 4.5)

    temperature = limit(temperature, 25, 40)
    humidity = limit(humidity, 40, 75)

    # Simulate battery replacement after it becomes very low
    if battery < 12:
        battery = 95.0

    battery = limit(battery, 10, 100)

    telemetry = {
        "device": "sensor-01",
        "temperature_c": round(temperature, 1),
        "humidity_pct": round(humidity, 1),
        "battery_pct": round(battery, 1),
        "status": "ONLINE",
    }

    try:
        publish.single(
            "iot/sensor-01/telemetry",
            json.dumps(telemetry),
            hostname=mqtt_host,
        )
        print(telemetry, flush=True)
    except Exception as error:
        print(f"Waiting for MQTT: {error}", flush=True)

    time.sleep(5)
