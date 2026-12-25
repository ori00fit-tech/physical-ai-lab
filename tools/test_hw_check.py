"""Tests ديال hw_check.py — بـ API مزور (بلا شبكة، بلا Docker)."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import hw_check  # noqa: E402


def args(**kw):
    base = dict(devices="nrf-ping,cc-observer", nrf="nrf-ping", cc="cc-observer", wifi="wifi-obs",
                minutes=10, label="")
    base.update(kw)
    return argparse.Namespace(**base)


class FakeApi:
    def __init__(self, devices=(), series=None, stats=None):
        self.devices, self.data, self.stats = list(devices), series or {}, stats or {}

    def get(self, path, **p):
        if path == "/api/devices":
            return self.devices
        if path == "/api/stats":
            return self.stats
        if path == "/api/telemetry":
            vals = self.data.get((p["device"], p["metric"]), [])
            return {"points": [{"time": f"t{i}", "value": v} for i, v in enumerate(vals)]}
        raise AssertionError(path)


def test_devices_pass_and_fail():
    on = [{"device": "nrf-ping", "online": True, "age_s": 3}, {"device": "cc-observer", "online": True, "age_s": 5}]
    assert hw_check.check_devices(FakeApi(on), args()).status == "PASS"
    off = [on[0], {"device": "cc-observer", "online": False, "age_s": 900}]
    r = hw_check.check_devices(FakeApi(off), args())
    assert r.status == "FAIL" and "cc-observer" in r.summary
    r = hw_check.check_devices(FakeApi(on[:1]), args())          # ما عمرو تصل
    assert r.status == "FAIL" and ("cc-observer", "ما عمرو تصل") in r.rows


def test_nrf_threshold_and_nodata():
    ok = FakeApi(series={("nrf-ping", "nrf_loss_pct"): [1, 2, 0, 3, 1, 2]})
    assert hw_check.check_nrf(ok, args()).status == "PASS"
    bad = FakeApi(series={("nrf-ping", "nrf_loss_pct"): [10, 8, 12, 9, 7, 11]})
    assert hw_check.check_nrf(bad, args()).status == "FAIL"
    assert hw_check.check_nrf(FakeApi(), args()).status == "NODATA"


def test_interference_needs_spike_and_recovery(monkeypatch):
    monkeypatch.setattr(hw_check, "lab_report_saw_interference", lambda api, m: None)
    calm = [0.5] * 10
    spike_back = [0.5] * 8 + [30, 40, 25] + [0.5] * 3
    spike_stuck = [0.5] * 8 + [30, 40, 25, 35]
    S = lambda v: FakeApi(series={("nrf-ping", "nrf_loss_pct"): v})   # noqa: E731
    assert hw_check.check_interference(S(spike_back), args()).status == "PASS"
    assert hw_check.check_interference(S(calm), args()).status == "FAIL"
    r = hw_check.check_interference(S(spike_stuck), args())
    assert r.status == "FAIL" and "ما رجعش" in r.summary
    assert hw_check.check_interference(S([1, 2]), args()).status == "NODATA"


def test_interference_fails_if_lab_report_missed_it(monkeypatch):
    monkeypatch.setattr(hw_check, "lab_report_saw_interference", lambda api, m: False)
    v = [0.5] * 8 + [30, 40, 25] + [0.5] * 3
    r = hw_check.check_interference(FakeApi(series={("nrf-ping", "nrf_loss_pct"): v}), args())
    assert r.status == "FAIL" and "Lab Report" in r.summary


def test_cc_snr_and_wall_label():
    api = FakeApi(series={("cc-observer", "cc_snr_db"): [25, 26, 24, 27, 25]})
    assert hw_check.check_cc(api, args()).status == "PASS"
    assert hw_check.check_cc(api, args(label="1 m")).status == "PASS"
    assert hw_check.check_cc(api, args(label="ورا الحيط")).status == "MANUAL"
    low = FakeApi(series={("cc-observer", "cc_snr_db"): [10, 12, 11, 9, 10]})
    assert hw_check.check_cc(low, args()).status == "FAIL"


def test_wifi_is_manual_with_values():
    api = FakeApi(series={("wifi-obs", "wifi_rssi_dbm"): [-55, -54], ("wifi-obs", "wifi_own_ch"): [6]})
    r = hw_check.check_wifi(api, args())
    assert r.status == "MANUAL" and ("channel ديالنا", "6") in r.rows
    assert hw_check.check_wifi(FakeApi(), args()).status == "NODATA"


def test_server_ram(monkeypatch):
    api = FakeApi(stats={"db_mb": 8.8, "tables": {"telemetry": {"rows": 10, "oldest": None}}})
    monkeypatch.setattr(hw_check, "docker_ram_mb", lambda: 300.0)
    assert hw_check.check_server(api, args()).status == "PASS"
    monkeypatch.setattr(hw_check, "docker_ram_mb", lambda: 2000.0)
    assert hw_check.check_server(api, args()).status == "FAIL"
    monkeypatch.setattr(hw_check, "docker_ram_mb", lambda: None)
    assert hw_check.check_server(api, args()).status == "MANUAL"


def test_docker_ram_parsing(monkeypatch):
    class P:
        stdout = "39.76MiB / 15.7GiB\n1.2GiB / 15.7GiB\n512KiB / 1GiB\n"
    monkeypatch.setattr(hw_check.shutil, "which", lambda x: "/usr/bin/docker")
    monkeypatch.setattr(hw_check.subprocess, "run", lambda *a, **k: P)
    assert round(hw_check.docker_ram_mb(), 1) == round(39.76 + 1.2 * 1024 + 0.5, 1)


def test_render_and_journal(tmp_path):
    rs = [hw_check.Result("2", "NRF24", "PASS", "ok", [("loss", "1%")]),
          hw_check.Result("7", "Logic", "MANUAL", "يدوي", [], "screenshot")]
    now = datetime(2026, 12, 25, 10, 30)
    md = hw_check.render(rs, now)
    assert "| 2 | NRF24 | ✅ PASS | ok |" in md and "💡 screenshot" in md
    p = hw_check.append_journal(md, now, tmp_path)
    hw_check.append_journal(md, now, tmp_path)
    text = p.read_text()
    assert p.name == "2026-12-25.md" and text.startswith("# 2026-12-25") and text.count("# 2026-12-25\n") == 1


def test_main_rejects_unknown_test_and_missing_token(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "x")
    assert hw_check.main(["9"]) == 2
    monkeypatch.delenv("API_TOKEN")
    assert hw_check.main(["1"]) == 2


def test_synthetic_devices_never_pass():
    rs = [hw_check.Result("2", "NRF24", "PASS", "loss 1%"), hw_check.Result("4", "CC", "PASS", "ok")]
    out = hw_check.mark_synthetic(rs, args(nrf="sim-nrf-ping"))
    assert out[0].status == "MANUAL" and "synthetic" in out[0].summary
    assert out[1].status == "PASS"                      # cc-observer حقيقي
