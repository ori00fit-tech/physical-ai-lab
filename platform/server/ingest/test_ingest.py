"""python -m pytest platform/server/ingest  (أو: python test_ingest.py)"""
from ingest import parse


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("✅", name)
