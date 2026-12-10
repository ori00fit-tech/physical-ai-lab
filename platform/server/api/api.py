"""api.py — Lab API (read-only) + dashboard صغير للهاتف.

    GET /api/health
    GET /api/devices                         كل الأجهزة + online/offline
    GET /api/devices/{device}/latest         آخر قيمة لكل metric
    GET /api/telemetry?device=&metric=&minutes=60
    GET /api/events?device=&limit=50
    GET /api/anomalies?device=&metric=&minutes=360&z=3
    GET /api/stats                           حجم DB، عدد الصفوف، أقدم بيانات
    GET /                                    dashboard (static/index.html)

الأمان:
    - DB role `api_reader` = SELECT فقط (ما يقدرش يكتب).
    - كل /api/* (غير health) خاصو:  Authorization: Bearer <API_TOKEN>
    - API_TOKEN خاوي ولا قصير (< 16) → 503. ما كاينش "mode بلا token".
    - Port مربوط بـ 127.0.0.1 افتراضياً (SSH tunnel / WireGuard).
"""
import hmac
import logging
import math
import os
import re
from contextlib import contextmanager
from pathlib import Path

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row

DATABASE_URL = os.environ.get("DATABASE_URL", "")
API_TOKEN = os.environ.get("API_TOKEN", "")
OFFLINE_AFTER_S = int(os.environ.get("OFFLINE_AFTER_S", "60"))   # 6× telemetry interval
NAME = r"^[A-Za-z0-9_.-]{1,64}$"
STATIC = Path(__file__).parent / "static"
MIN_TOKEN_LEN = 16

log = logging.getLogger("api")
if len(API_TOKEN) < MIN_TOKEN_LEN:
    log.error("API_TOKEN missing or shorter than %d chars — protected endpoints will answer 503. "
              "Run ./init.sh", MIN_TOKEN_LEN)

app = FastAPI(title="PHYSICAL AI LAB API", version="0.5",
              docs_url="/api/docs", openapi_url="/api/openapi.json")


# ---------------------------------------------------------------- helpers
def require_token(request: Request):
    # Fail closed: token ناقص = الباب مسدود، ماشي محلول
    if len(API_TOKEN) < MIN_TOKEN_LEN:
        raise HTTPException(503, "API_TOKEN not configured on server (run ./init.sh)")
    auth = request.headers.get("authorization", "")
    given = auth[7:] if auth.lower().startswith("bearer ") else ""
    if not hmac.compare_digest(given.encode(), API_TOKEN.encode()):
        raise HTTPException(401, "bad or missing token",
                            headers={"WWW-Authenticate": "Bearer"})


@contextmanager
def db():
    try:
        conn = psycopg.connect(DATABASE_URL, row_factory=dict_row,
                               connect_timeout=5, autocommit=True)
    except psycopg.OperationalError as e:
        raise HTTPException(503, f"database unavailable: {e.__class__.__name__}") from e
    try:
        yield conn
    finally:
        conn.close()


def query(sql: str, params=None):
    with db() as conn, conn.cursor() as cur:
        cur.execute(sql, params or {})
        return cur.fetchall()


def zscore_anomalies(points, z: float = 3.0, min_points: int = 10):
    """points = [(time, value), ...] → اللي بعاد على المتوسط بأكثر من z × std.
    Pure function (ما فيهاش DB) → سهلة فـ tests."""
    vals = [v for _, v in points]
    n = len(vals)
    if n < min_points:
        return {"n": n, "mean": None, "std": None, "anomalies": []}
    mean = sum(vals) / n
    std = math.sqrt(sum((v - mean) ** 2 for v in vals) / n)
    out = []
    if std > 0:
        for t, v in points:
            score = (v - mean) / std
            if abs(score) >= z:
                out.append({"time": t, "value": v, "z": round(score, 2)})
    return {"n": n, "mean": round(mean, 3), "std": round(std, 3), "anomalies": out}


# ---------------------------------------------------------------- routes
@app.get("/api/health")
def health():
    try:
        query("SELECT 1 AS ok")
        return {"status": "ok", "db": "ok"}
    except HTTPException:
        return {"status": "degraded", "db": "down"}


@app.get("/api/devices", dependencies=[Depends(require_token)])
def devices():
    rows = query("""
        SELECT device, status, last_seen,
               EXTRACT(EPOCH FROM now() - last_seen)::int AS age_s
        FROM devices ORDER BY device""")
    for r in rows:
        # LWT ما كيوصلش ديما (مثلاً broker طاح) → نحكمو حتى بالعمر
        r["online"] = r["status"] == "online" and r["age_s"] <= OFFLINE_AFTER_S
    return rows


@app.get("/api/devices/{device}/latest", dependencies=[Depends(require_token)])
def latest(device: str):
    if not re.match(NAME, device):
        raise HTTPException(422, "bad device id")
    rows = query("""
        SELECT DISTINCT ON (metric) metric, value, time
        FROM telemetry
        WHERE device = %(d)s AND time > now() - interval '1 day'
        ORDER BY metric, time DESC""", {"d": device})
    if not rows:
        raise HTTPException(404, "no recent data for this device")
    return {"device": device, "metrics": {r["metric"]: {"value": r["value"], "time": r["time"]}
                                          for r in rows}}


@app.get("/api/telemetry", dependencies=[Depends(require_token)])
def telemetry(device: str = Query(..., pattern=NAME),
              metric: str = Query(..., pattern=NAME),
              minutes: int = Query(60, ge=1, le=60 * 24 * 30),
              limit: int = Query(2000, ge=1, le=10000)):
    rows = query("""
        SELECT time, value FROM (
            SELECT time, value FROM telemetry
            WHERE device = %(d)s AND metric = %(m)s
              AND time > now() - make_interval(mins => %(min)s)
            ORDER BY time DESC LIMIT %(lim)s) t
        ORDER BY time""", {"d": device, "m": metric, "min": minutes, "lim": limit})
    return {"device": device, "metric": metric, "points": rows}


@app.get("/api/events", dependencies=[Depends(require_token)])
def events(device: str | None = Query(None, pattern=NAME),
           limit: int = Query(50, ge=1, le=500)):
    return query("""
        SELECT time, device, type, data FROM events
        WHERE %(d)s::text IS NULL OR device = %(d)s
        ORDER BY time DESC LIMIT %(lim)s""", {"d": device, "lim": limit})


@app.get("/api/anomalies", dependencies=[Depends(require_token)])
def anomalies(device: str = Query(..., pattern=NAME),
              metric: str = Query(..., pattern=NAME),
              minutes: int = Query(360, ge=10, le=60 * 24 * 30),
              z: float = Query(3.0, ge=1.0, le=10.0)):
    rows = query("""
        SELECT time, value FROM telemetry
        WHERE device = %(d)s AND metric = %(m)s
          AND time > now() - make_interval(mins => %(min)s)
        ORDER BY time LIMIT 50000""", {"d": device, "m": metric, "min": minutes})
    result = zscore_anomalies([(r["time"], r["value"]) for r in rows], z=z)
    return {"device": device, "metric": metric, "minutes": minutes, "z": z, **result}


@app.get("/api/stats", dependencies=[Depends(require_token)])
def stats():
    """باش تراقب الحجم: واش retention خدام؟ واش DB كتكبر بزاف؟"""
    [db_row] = query("SELECT pg_database_size(current_database()) AS bytes")
    tables = query("""
        SELECT 'telemetry' AS name, count(*) AS rows, min(time) AS oldest FROM telemetry
        UNION ALL SELECT 'events', count(*), min(time) FROM events
        UNION ALL SELECT 'telemetry_hourly', count(*), min(hour) FROM telemetry_hourly""")
    return {"db_bytes": db_row["bytes"],
            "db_mb": round(db_row["bytes"] / 1024 / 1024, 1),
            "tables": {t["name"]: {"rows": t["rows"], "oldest": t["oldest"]} for t in tables}}


# ---------------------------------------------------------------- dashboard
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    return FileResponse(STATIC / "manifest.webmanifest",
                        media_type="application/manifest+json")
