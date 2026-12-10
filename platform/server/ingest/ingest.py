"""ingest.py — MQTT (lab/#) → PostgreSQL.

Topics:
    lab/<device>/telemetry  JSON {metric: number, ...}  → telemetry (narrow rows)
    lab/<device>/event      JSON {"type": ..., ...}      → events (jsonb)
    lab/<device>/status     "online" | "offline"         → devices
"""
import json
import logging
import os
import time

import paho.mqtt.client as mqtt
import psycopg

log = logging.getLogger("ingest")

MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USER = os.environ.get("MQTT_USER", "ingest")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD", "")


# ---------------------------------------------------------------- parsing
def parse(topic: str, payload: bytes):
    """Return a list of (kind, data) tuples. Pure function → easy to test."""
    parts = topic.split("/")
    if len(parts) != 3 or parts[0] != "lab" or not parts[1]:
        return []
    _, device, kind = parts
    text = payload.decode("utf-8", errors="replace").strip()

    if kind == "status":
        if text in ("online", "offline"):
            return [("status", {"device": device, "status": text})]
        return []

    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return []
    if not isinstance(obj, dict):
        return []

    if kind == "telemetry":
        return [
            ("telemetry", {"device": device, "metric": k, "value": float(v)})
            for k, v in obj.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        ]
    if kind == "event":
        return [("event", {"device": device,
                           "type": str(obj.get("type", "unknown")),
                           "data": obj})]
    return []


# ---------------------------------------------------------------- storage
SQL = {
    "telemetry": "INSERT INTO telemetry (device, metric, value) VALUES (%(device)s, %(metric)s, %(value)s)",
    "event": "INSERT INTO events (device, type, data) VALUES (%(device)s, %(type)s, %(data)s)",
    "status": """INSERT INTO devices (device, status, last_seen) VALUES (%(device)s, %(status)s, now())
                 ON CONFLICT (device) DO UPDATE SET status = EXCLUDED.status, last_seen = now()""",
    "seen": """INSERT INTO devices (device, status, last_seen) VALUES (%(device)s, 'online', now())
               ON CONFLICT (device) DO UPDATE SET last_seen = now()""",
}


class Store:
    def __init__(self, url: str):
        self.url = url
        self.conn = None

    def _connect(self):
        while True:
            try:
                self.conn = psycopg.connect(self.url, autocommit=True)
                log.info("DB connected")
                return
            except psycopg.OperationalError as e:
                log.warning("DB not ready (%s) — retry in 3s", e)
                time.sleep(3)

    def write(self, rows):
        if not rows:
            return
        for attempt in (1, 2):
            try:
                if self.conn is None or self.conn.closed:
                    self._connect()
                with self.conn.cursor() as cur:
                    for kind, data in rows:
                        params = dict(data)
                        if kind == "event":
                            params["data"] = json.dumps(data["data"])
                        cur.execute(SQL[kind], params)
                    if rows[0][0] in ("telemetry", "event"):
                        cur.execute(SQL["seen"], {"device": rows[0][1]["device"]})
                return
            except psycopg.OperationalError as e:
                log.warning("DB write failed (%s), attempt %d", e, attempt)
                self.conn = None


# ---------------------------------------------------------------- mqtt
def main():
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(message)s")
    store = Store(os.environ["DATABASE_URL"])
    store._connect()

    def on_connect(client, userdata, flags, reason_code, properties):
        log.info("MQTT connected (%s) — subscribing lab/#", reason_code)
        client.subscribe("lab/#", qos=1)

    def on_message(client, userdata, msg):
        rows = parse(msg.topic, msg.payload)
        if rows:
            store.write(rows)
            log.debug("%s → %d rows", msg.topic, len(rows))
        else:
            log.info("ignored %s", msg.topic)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="lab-ingest")
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(1, 30)
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=30)
    client.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
