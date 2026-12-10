"""python -m pytest platform/server/ingest  (أو: python test_ingest.py)"""
import math

from ingest import MAX_PAYLOAD, Store, handle, parse


def test_telemetry_numbers_only():
    rows = parse("lab/node-1/telemetry",
                 b'{"temp_c":22.5,"humidity":48,"ok":true,"name":"x"}')
    metrics = {r[1]["metric"]: r[1]["value"] for r in rows}
    assert metrics == {"temp_c": 22.5, "humidity": 48.0}   # bool/str مرفوضين


def test_event():
    [(kind, data)] = parse("lab/node-1/event", b'{"type":"motion","count":3}')
    assert kind == "event" and data["type"] == "motion" and data["data"]["count"] == 3


def test_status():
    assert parse("lab/node-1/status", b"online") == [
        ("status", {"device": "node-1", "status": "online"})]
    assert parse("lab/node-1/status", b"hacked") == []


def test_rejects_bad_input():
    assert parse("lab/node-1/telemetry", b"not json") == []
    assert parse("lab/node-1/telemetry", b"[1,2]") == []
    assert parse("other/node-1/telemetry", b'{"a":1}') == []
    assert parse("lab//telemetry", b'{"a":1}') == []
    assert parse("lab/node-1/unknown", b'{"a":1}') == []


# ---- regressions: payloads اللي كانو كيطيحو الخدمة
def test_huge_int_does_not_crash():
    huge = b'{"t":1' + b"0" * 400 + b',"ok":1}'
    assert [r[1]["metric"] for r in parse("lab/n1/telemetry", huge)] == ["ok"]


def test_nan_and_inf_rejected():
    rows = parse("lab/n1/telemetry", b'{"a":NaN,"b":Infinity,"c":-Infinity,"d":1}')
    assert [r[1]["metric"] for r in rows] == ["d"]
    assert all(math.isfinite(r[1]["value"]) for r in rows)


def test_event_null_bytes_and_nan_cleaned():
    [(_, data)] = parse("lab/n1/event", b'{"type":"x","s":"a\\u0000b","n":NaN}')
    assert data["data"] == {"type": "x", "s": "ab", "n": None}


def test_bad_names_and_sizes():
    assert parse("lab/n1/event", b'{"type":"' + b"x" * 100 + b'"}')[0][1]["type"] == "unknown"
    assert parse("lab/bad id/telemetry", b'{"a":1}') == []
    assert parse("lab/n1/telemetry", b'{"bad metric":1}') == []
    big = b'{"a":1,"pad":"' + b"x" * MAX_PAYLOAD + b'"}'
    assert parse("lab/n1/telemetry", big) == []
    many = "{" + ",".join(f'"m{i}":{i}' for i in range(100)) + "}"
    assert len(parse("lab/n1/telemetry", many.encode())) == 32


def test_deep_json_does_not_crash():
    deep = b'{"type":"x","d":' + b"[" * 100000 + b"]" * 100000 + b"}"
    assert parse("lab/n1/event", deep) == []


class _BoomStore(Store):
    def __init__(self):
        super().__init__("unused")

    def write(self, rows):
        raise RuntimeError("boom")


def test_handle_never_raises():
    handle(_BoomStore(), "lab/n1/telemetry", b'{"a":1}')   # ما خاصهاش ترمي


# ---- with DB (غير إلا TEST_DATABASE_URL معمّر — كيمسح الجداول!)
import os  # noqa: E402

import pytest  # noqa: E402

TEST_DB = os.environ.get("TEST_DATABASE_URL")


@pytest.mark.skipif(not TEST_DB, reason="TEST_DATABASE_URL not set")
def test_store_writes_and_survives_bad_rows():
    import psycopg
    with psycopg.connect(TEST_DB, autocommit=True) as c:
        c.execute("TRUNCATE telemetry, telemetry_hourly, events, devices")
    s = Store(TEST_DB)
    assert s.write(parse("lab/n1/telemetry", b'{"temp_c":21.5}'))
    # row خايبة (NUL ف type ما دازتش من parse) → ترفض بلا exception
    assert s.write([("event", {"device": "n1", "type": "a\x00b", "data": {}})]) is False
    assert s.dropped == 1
    assert s.write(parse("lab/n1/event", b'{"type":"motion"}'))   # الاتصال باقي خدام
    with psycopg.connect(TEST_DB) as c:
        assert c.execute("SELECT count(*) FROM telemetry").fetchone()[0] == 1
        assert c.execute("SELECT count(*) FROM events").fetchone()[0] == 1
        assert c.execute("SELECT status FROM devices").fetchone()[0] == "online"


@pytest.mark.skipif(not TEST_DB, reason="TEST_DATABASE_URL not set")
def test_retention_rolls_up_then_deletes():
    import psycopg

    from ingest import prune
    with psycopg.connect(TEST_DB, autocommit=True) as c:
        c.execute("TRUNCATE telemetry, telemetry_hourly, events, devices")
        # 100 يوم ديال البيانات: كل 30 دقيقة → قيم 1..N
        c.execute("""INSERT INTO telemetry (time, device, metric, value)
                     SELECT date_trunc('hour', now()) - make_interval(mins => 30 * g), 'n1', 'temp_c', g
                     FROM generate_series(1, 4800) g""")
        c.execute("""INSERT INTO events (time, device, type) VALUES
                     (now() - interval '400 days', 'n1', 'old'), (now(), 'n1', 'new')""")
        before = c.execute("SELECT count(*), sum(value) FROM telemetry "
                           "WHERE time < now() - interval '90 days'").fetchone()

        rolled, deleted = prune(c, days=90, event_days=365)

        assert deleted == 1
        assert c.execute("SELECT min(time) > now() - interval '90 days' FROM telemetry").fetchone()[0]
        n, total = c.execute("SELECT sum(n), sum(avg * n) FROM telemetry_hourly").fetchone()
        assert n == before[0] and abs(total - before[1]) < 1e-6     # ما ضاع حتى قياس
        assert rolled > 0
        assert prune(c, days=90, event_days=365) == (0, 0)            # المرة الثانية: والو
        # قياس كل 30 دقيقة → ساعة كاملة = 2 قياسات
        assert c.execute("SELECT max(n) FROM telemetry_hourly").fetchone()[0] == 2


@pytest.mark.skipif(not TEST_DB, reason="TEST_DATABASE_URL not set")
def test_retention_merges_into_existing_hour():
    import psycopg

    from ingest import prune
    with psycopg.connect(TEST_DB, autocommit=True) as c:
        c.execute("TRUNCATE telemetry, telemetry_hourly")
        h = "date_trunc('hour', now() - interval '100 days')"
        c.execute(f"INSERT INTO telemetry_hourly VALUES ({h}, 'n1', 't', 2, 10, 9, 11)")
        c.execute(f"INSERT INTO telemetry (time, device, metric, value) VALUES "
                  f"({h} + interval '5 min', 'n1', 't', 40), ({h} + interval '6 min', 'n1', 't', 1)")
        prune(c, days=90, event_days=0)
        assert c.execute("SELECT n, avg, min, max FROM telemetry_hourly").fetchone() == (4, 15.25, 1, 40)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("✅", name)
