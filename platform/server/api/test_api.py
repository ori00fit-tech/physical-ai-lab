"""python -m pytest platform/server/api

Tests ديال DB كيخدمو غير إلا TEST_DATABASE_URL معمّر (DB فارغة ديال tests، فيها schema).
⚠️ كيمسحو الجداول — عمرك ما تحطو DB الحقيقية.
"""
import datetime as dt
import os

import pytest
from fastapi.testclient import TestClient

import api

TEST_DB = os.environ.get("TEST_DATABASE_URL")
needs_db = pytest.mark.skipif(not TEST_DB, reason="TEST_DATABASE_URL not set")


def t(i):
    return dt.datetime(2026, 1, 1) + dt.timedelta(minutes=i)


# ---- pure
def test_zscore_finds_spike():
    pts = [(t(i), 20.0 + (i % 3) * 0.1) for i in range(50)] + [(t(50), 45.0)]
    r = api.zscore_anomalies(pts, z=3)
    assert [a["value"] for a in r["anomalies"]] == [45.0]


def test_zscore_needs_enough_points_and_variance():
    assert api.zscore_anomalies([(t(0), 1.0)])["anomalies"] == []
    assert api.zscore_anomalies([(t(i), 5.0) for i in range(20)])["anomalies"] == []


TOKEN = "t" * 32
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def test_token_required(monkeypatch):
    monkeypatch.setattr(api, "API_TOKEN", TOKEN)
    c = TestClient(api.app)
    assert c.get("/api/devices").status_code == 401
    assert c.get("/api/devices", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert c.get("/api/devices", headers={"Authorization": TOKEN}).status_code == 401   # بلا Bearer


def test_fails_closed_without_token(monkeypatch):
    # الخطأ القديم: API_TOKEN خاوي = بلا مصادقة. دابا = 503 لكل /api/* المحمية
    c = TestClient(api.app)
    for bad in ("", "short"):
        monkeypatch.setattr(api, "API_TOKEN", bad)
        for path in ("/api/devices", "/api/events", "/api/stats",
                     "/api/telemetry?device=n1&metric=t", "/api/devices/n1/latest"):
            assert c.get(path).status_code == 503, (bad, path)
            assert c.get(path, headers={"Authorization": "Bearer "}).status_code == 503


def test_validation_rejects_bad_names(monkeypatch):
    monkeypatch.setattr(api, "API_TOKEN", TOKEN)
    c = TestClient(api.app, headers=AUTH)
    assert c.get("/api/telemetry", params={"device": "x;drop", "metric": "t"}).status_code == 422
    assert c.get("/api/telemetry", params={"device": "n1", "metric": "t", "minutes": 0}).status_code == 422


def test_dashboard_served():
    r = TestClient(api.app).get("/")
    assert r.status_code == 200 and "PHYSICAL AI LAB" in r.text


def test_health_without_db(monkeypatch):
    monkeypatch.setattr(api, "DATABASE_URL", "postgresql://nobody@127.0.0.1:1/x")
    assert TestClient(api.app).get("/api/health").json()["db"] == "down"


# ---- with DB
@pytest.fixture
def client(monkeypatch):
    import psycopg
    with psycopg.connect(TEST_DB, autocommit=True) as conn:
        conn.execute("TRUNCATE telemetry, telemetry_hourly, events, devices")
        conn.execute("INSERT INTO devices VALUES ('n1','online',now()), ('n2','online',now() - interval '1 hour')")
        conn.execute("""INSERT INTO telemetry (time, device, metric, value)
                        SELECT now() - make_interval(mins => g), 'n1', 'temp_c', 22 + (g % 2) * 0.2
                        FROM generate_series(1, 40) g""")
        conn.execute("INSERT INTO telemetry (time, device, metric, value) VALUES (now(), 'n1', 'temp_c', 60)")
        conn.execute("""INSERT INTO events (device, type, data) VALUES ('n1','motion','{"count":1}')""")
    monkeypatch.setattr(api, "DATABASE_URL", TEST_DB)
    monkeypatch.setattr(api, "API_TOKEN", TOKEN)
    return TestClient(api.app, headers=AUTH)


@needs_db
def test_devices_online_uses_age(client):
    devs = {d["device"]: d["online"] for d in client.get("/api/devices").json()}
    assert devs == {"n1": True, "n2": False}   # n2: status online ولكن ساكت 1h


@needs_db
def test_latest_and_series(client):
    assert client.get("/api/devices/n1/latest").json()["metrics"]["temp_c"]["value"] == 60
    assert client.get("/api/devices/nope/latest").status_code == 404
    pts = client.get("/api/telemetry", params={"device": "n1", "metric": "temp_c"}).json()["points"]
    assert len(pts) == 41 and pts[-1]["value"] == 60      # مرتبين من القديم للجديد


@needs_db
def test_stats(client):
    st = client.get("/api/stats").json()
    assert st["db_bytes"] > 0 and st["tables"]["telemetry"]["rows"] == 41


@needs_db
def test_events_and_anomalies(client):
    assert client.get("/api/events").json()[0]["type"] == "motion"
    r = client.get("/api/anomalies", params={"device": "n1", "metric": "temp_c"}).json()
    assert [a["value"] for a in r["anomalies"]] == [60]
