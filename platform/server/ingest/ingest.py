"""ingest.py — MQTT (lab/#) → PostgreSQL.

Topics:
    lab/<device>/telemetry  JSON {metric: number, ...}  → telemetry (narrow rows)
    lab/<device>/event      JSON {"type": ..., ...}      → events (jsonb)
    lab/<device>/status     "online" | "offline"         → devices

قاعدة ذهبية: حتى payload (مهما كان خايب) ما يقدرش يطيّح الخدمة.

Retention (thread فـ الخلفية، كل PRUNE_EVERY_S):
    telemetry > RETENTION_DAYS        → تلخيص ساعي فـ telemetry_hourly ثم مسح
    events    > EVENT_RETENTION_DAYS  → مسح
    0 = ما تمسح والو
"""
import json
import logging
import math
import os
import re
import threading
import time

import paho.mqtt.client as mqtt
import psycopg

log = logging.getLogger("ingest")

MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USER = os.environ.get("MQTT_USER", "ingest")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD", "")

MAX_PAYLOAD = 4096          # bytes — ESP32 كيصيفط < 512
MAX_METRICS = 32            # metrics فـ message وحدة
RETENTION_DAYS = int(os.environ.get("RETENTION_DAYS", "90"))
EVENT_RETENTION_DAYS = int(os.environ.get("EVENT_RETENTION_DAYS", "365"))
PRUNE_EVERY_S = int(os.environ.get("PRUNE_EVERY_S", "3600"))
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")   # device / metric / event type


# ---------------------------------------------------------------- parsing
def _finite_float(v):
    """Number → float محدود، ولا None (bool, str, NaN, Inf, int كبير بزاف)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    try:
        f = float(v)
    except (OverflowError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _clean(obj):
    """كيحيد \\u0000 (Postgres JSONB ما كيقبلوش) و NaN/Inf (ماشي JSON صحيح)."""
    if isinstance(obj, str):
        return obj.replace("\x00", "")
    if isinstance(obj, dict):
        return {_clean(str(k)): _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def parse(topic: str, payload: bytes):
    """Return a list of (kind, data) tuples. Pure function → easy to test.
    ما كترمي حتى exception: input خايب = []."""
    try:
        return _parse(topic, payload)
    except Exception:   # noqa: BLE001 — آخر حاجز
        log.exception("parse failed for %s", topic)
        return []


def _parse(topic: str, payload: bytes):
    parts = topic.split("/")
    if len(parts) != 3 or parts[0] != "lab" or not NAME_RE.match(parts[1]):
        return []
    _, device, kind = parts
    if len(payload) > MAX_PAYLOAD:
        return []
    text = payload.decode("utf-8", errors="replace").strip()

    if kind == "status":
        if text in ("online", "offline"):
            return [("status", {"device": device, "status": text})]
        return []

    try:
        obj = json.loads(text)
    except (json.JSONDecodeError, RecursionError):
        return []
    if not isinstance(obj, dict):
        return []

    if kind == "telemetry":
        rows = []
        for k, v in obj.items():
            f = _finite_float(v)
            if f is not None and NAME_RE.match(k):
                rows.append(("telemetry", {"device": device, "metric": k, "value": f}))
        return rows[:MAX_METRICS]
    if kind == "event":
        etype = str(obj.get("type", "unknown"))
        if not NAME_RE.match(etype):
            etype = "unknown"
        return [("event", {"device": device, "type": etype, "data": _clean(obj)})]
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
        self.dropped = 0

    def _connect(self):
        while True:
            try:
                self.conn = psycopg.connect(self.url, autocommit=True)
                log.info("DB connected")
                return
            except psycopg.OperationalError as e:
                log.warning("DB not ready (%s) — retry in 3s", e)
                time.sleep(3)

    def write(self, rows) -> bool:
        """True = تسجلو. False = تخلاو (مسجل فـ log)."""
        if not rows:
            return True
        for attempt in (1, 2):
            try:
                if self.conn is None or self.conn.closed:
                    self._connect()
                # transaction وحدة: يا كلشي يا والو
                with self.conn.transaction(), self.conn.cursor() as cur:
                    for kind, data in rows:
                        params = dict(data)
                        if kind == "event":
                            params["data"] = json.dumps(data["data"], allow_nan=False)
                        cur.execute(SQL[kind], params)
                    if rows[0][0] in ("telemetry", "event"):
                        cur.execute(SQL["seen"], {"device": rows[0][1]["device"]})
                return True
            except psycopg.OperationalError as e:
                log.warning("DB write failed (%s), attempt %d", e, attempt)
                self.conn = None
            except (psycopg.Error, ValueError, TypeError) as e:
                # DataError, IntegrityError… = البيانات نفسها خايبة → ما نعاودوش
                log.error("rejected %d rows from %s: %s",
                          len(rows), rows[0][1].get("device"), e)
                break
        self.dropped += len(rows)
        log.error("DROPPED %d rows (total dropped: %d)", len(rows), self.dropped)
        return False


# ---------------------------------------------------------------- retention
# Statement واحد = atomic: الصفوف كيتمسحو ghir إلا تلخصو.
# كنمشيو نهار بنهار (من الأقدم) باش ما نبلوكيوش DB بـ delete كبير.
ROLLUP_SQL = """
WITH old AS (
    DELETE FROM telemetry
    WHERE time < LEAST(now() - make_interval(days => %(days)s),
                       (SELECT min(time) FROM telemetry) + interval '1 day')
    RETURNING time, device, metric, value
)
INSERT INTO telemetry_hourly AS h (hour, device, metric, n, avg, min, max)
SELECT date_trunc('hour', time), device, metric, count(*), avg(value), min(value), max(value)
FROM old GROUP BY 1, 2, 3
ON CONFLICT (hour, device, metric) DO UPDATE SET
    avg = (h.avg * h.n + EXCLUDED.avg * EXCLUDED.n) / (h.n + EXCLUDED.n),
    n   = h.n + EXCLUDED.n,
    min = LEAST(h.min, EXCLUDED.min),
    max = GREATEST(h.max, EXCLUDED.max)
"""
EVENTS_SQL = "DELETE FROM events WHERE time < now() - make_interval(days => %(days)s)"


def prune(conn, days=RETENTION_DAYS, event_days=EVENT_RETENTION_DAYS, max_batches=1000):
    """Return (hourly_rows_upserted, events_deleted). conn = autocommit."""
    rolled = deleted = 0
    if days > 0:
        for _ in range(max_batches):
            cur = conn.execute(ROLLUP_SQL, {"days": days})
            if cur.rowcount <= 0:
                break
            rolled += cur.rowcount
    if event_days > 0:
        deleted = conn.execute(EVENTS_SQL, {"days": event_days}).rowcount
    return rolled, deleted


def retention_loop(url: str, stop: threading.Event):
    if RETENTION_DAYS <= 0 and EVENT_RETENTION_DAYS <= 0:
        log.info("retention disabled")
        return
    log.info("retention: telemetry %sd → hourly, events %sd, every %ss",
             RETENTION_DAYS, EVENT_RETENTION_DAYS, PRUNE_EVERY_S)
    while not stop.wait(60 if PRUNE_EVERY_S > 60 else PRUNE_EVERY_S):
        try:
            with psycopg.connect(url, autocommit=True) as conn:
                rolled, deleted = prune(conn)
            if rolled or deleted:
                log.info("retention: %d hourly rows upserted, %d events deleted", rolled, deleted)
        except psycopg.errors.UndefinedTable:
            log.error("retention: telemetry_hourly ما كاينش — DB قديمة. "
                      "دير db/init/04-retention.sql (platform/README.md → Upgrade v0.4 → v0.5)")
        except Exception:   # noqa: BLE001 — retention ما خاصهاش تطيح ingest
            log.exception("retention failed — retry next round")
        if stop.wait(max(PRUNE_EVERY_S - 60, 0)):
            return


# ---------------------------------------------------------------- mqtt
def handle(store: Store, topic: str, payload: bytes):
    """on_message logic — ما كترمي حتى exception (paho كيطيح بيها)."""
    try:
        rows = parse(topic, payload)
        if rows:
            store.write(rows)
            log.debug("%s → %d rows", topic, len(rows))
        else:
            log.info("ignored %s", topic)
    except Exception:   # noqa: BLE001
        log.exception("unexpected error on %s", topic)


def main():
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(message)s")
    store = Store(os.environ["DATABASE_URL"])
    store._connect()
    threading.Thread(target=retention_loop, args=(store.url, threading.Event()),
                     daemon=True, name="retention").start()

    def on_connect(client, userdata, flags, reason_code, properties):
        log.info("MQTT connected (%s) — subscribing lab/#", reason_code)
        client.subscribe("lab/#", qos=1)

    def on_message(client, userdata, msg):
        handle(store, msg.topic, msg.payload)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="lab-ingest")
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(1, 30)
    # connect_async: إلا broker مازال ما طلعش، loop_forever كيعاود بوحدو
    client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
    client.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
