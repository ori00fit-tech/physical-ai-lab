"""Tests ديال report.py — بلا API حقيقي (fake) وبلا شبكة (local HTTP server)."""
import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

import report

T0 = datetime(2026, 12, 24, 22, 0, tzinfo=timezone.utc)


def pts(minutes, value, z):
    return [{"time": (T0 + timedelta(minutes=m)).isoformat(), "value": value, "z": z} for m in minutes]


def ep(device, metric, start, end, peak, z):
    return report.Episode(device, metric, T0 + timedelta(minutes=start), T0 + timedelta(minutes=end),
                          3, peak, z)


COV = {("cc-observer", "cc_rssi_dbm"): 700, ("cc-observer", "cc_loss_pct"): 700}
ONLINE = [{"device": d, "online": True, "age_s": 5} for d in ("nrf-ping", "cc-observer", "wifi-obs")]


# ---------------------------------------------------------------- episodes
def test_points_close_in_time_become_one_episode():
    eps = report.to_episodes("nrf-ping", "nrf_loss_pct", pts([0, 1, 2], 20, 8) + pts([30, 31], 15, 6))
    assert len(eps) == 2
    assert (eps[0].n, eps[1].n) == (3, 2)


def test_peak_is_largest_abs_z():
    a = pts([0], 10, 4) + pts([1], 40, 12) + pts([2], 20, 6)
    [e] = report.to_episodes("nrf-ping", "nrf_loss_pct", a)
    assert (e.peak, e.z) == (40, 12)


def test_good_direction_is_ignored():
    # loss هبط (z سالب) ماشي مشكل · RSSI طلع (z موجب) ماشي مشكل
    assert report.to_episodes("n", "nrf_loss_pct", pts([0], 0, -4)) == []
    assert report.to_episodes("w", "wifi_rssi_dbm", pts([0], -40, 5)) == []
    assert len(report.to_episodes("d", "temp_c", pts([0], 10, -5))) == 1   # both


# ---------------------------------------------------------------- rules
def test_nrf_with_wifi_drop_is_24ghz_interference():
    eps = [ep("nrf-ping", "nrf_loss_pct", 0, 4, 27, 9), ep("wifi-obs", "wifi_rssi_dbm", 1, 4, -67, -8)]
    [i] = report.explain(eps, ONLINE, COV)
    assert i.rule == "rf24-interference"
    assert "433" in i.detail                      # CC1101 عندو بيانات كافية وما تأثرش


def test_no_cc_claim_without_enough_cc_data():
    eps = [ep("nrf-ping", "nrf_loss_pct", 0, 4, 27, 9), ep("wifi-obs", "wifi_rssi_dbm", 1, 4, -67, -8)]
    thin = {("cc-observer", "cc_rssi_dbm"): 5}
    for cov in (None, thin):
        [i] = report.explain(eps, ONLINE, cov)
        assert "433" not in i.detail                  # ما نقولوش "ما تأثرش" بلا دليل


def test_single_point_is_never_an_accusation():
    one = report.Episode("nrf-ping", "nrf_loss_pct", T0, T0, 1, 90, 9)
    [i] = report.explain([one], ONLINE)
    assert i.severity == "info" and "صدفة" in i.detail


def test_nrf_and_cc_together_is_location_problem():
    eps = [ep("nrf-ping", "nrf_loss_pct", 0, 4, 30, 9), ep("cc-observer", "cc_loss_pct", 0, 4, 40, 7)]
    [i] = report.explain(eps, ONLINE)
    assert i.rule == "both-radios"


def test_nrf_alone_is_weak_link_and_crit_when_huge():
    [i] = report.explain([ep("nrf-ping", "nrf_loss_pct", 0, 4, 80, 9)], ONLINE)
    assert (i.rule, i.severity) == ("nrf-weak", "crit")


def test_cc_signal_drop_without_noise_is_distance():
    eps = [ep("cc-observer", "cc_rssi_dbm", 0, 20, -86, -4), ep("cc-observer", "cc_loss_pct", 1, 19, 1.4, 7)]
    [i] = report.explain(eps, ONLINE)
    assert i.rule == "cc-signal" and "ماشي تشويش" in i.detail and i.severity == "warn"


def test_cc_signal_drop_with_noise_is_interference():
    eps = [ep("cc-observer", "cc_rssi_dbm", 0, 5, -90, -5), ep("cc-observer", "cc_noise_dbm", 0, 5, -80, 6)]
    [i] = report.explain(eps, ONLINE)
    assert i.title == "CC1101: ضجيج زايد"


def test_events_far_apart_are_not_linked():
    eps = [ep("nrf-ping", "nrf_loss_pct", 0, 4, 27, 9), ep("wifi-obs", "wifi_rssi_dbm", 60, 64, -67, -8)]
    rules = sorted(i.rule for i in report.explain(eps, ONLINE))
    assert rules == ["nrf-weak", "wifi_rssi_dbm"]


def test_each_episode_explained_once():
    eps = [ep("nrf-ping", "nrf_loss_pct", 0, 4, 27, 9), ep("wifi-obs", "wifi_rssi_dbm", 1, 4, -67, -8)]
    assert len(report.explain(eps, ONLINE)) == 1   # Wi-Fi ما كيتعاودش بوحدو


def test_offline_device_and_severity_by_age():
    devs = [{"device": "a", "online": False, "age_s": 120}, {"device": "b", "online": False, "age_s": 7200}]
    by = {i.device: i for i in report.explain([], devs)}
    assert by["a"].severity == "warn" and "دقايق" in by["a"].detail
    assert by["b"].severity == "crit"


def test_ago_words():
    assert report.ago(30) == "30 ثانية"
    assert report.ago(60) == "دقيقة"
    assert report.ago(540) == "9 دقايق"
    assert report.ago(7200) == "2 سوايع"


# ---------------------------------------------------------------- render + alerts
def test_render_all_good():
    md = report.render([], [], ONLINE, 360, T0)
    assert "🟢 كلشي مزيان" in md and "ما كاين والو غريب" in md
    assert "فرضيات" in md                           # ديما كنقولو حدود التحليل


def test_render_lists_thin_metrics():
    md = report.render([], [], ONLINE, 360, T0, thin=[("cc-observer", "cc_rssi_dbm", 12)])
    assert "CC1101 signal: 12 نقطة ghir" in md


def test_render_with_ai_keeps_facts():
    eps = [ep("nrf-ping", "nrf_loss_pct", 0, 4, 80, 9)]
    md = report.render(report.explain(eps, ONLINE), eps, ONLINE, 360, T0, "ملخص.", "m")
    assert "🧠 ملخص AI (m)" in md and "🔴" in md and "| `nrf-ping` | NRF24 loss |" in md


def test_alerts_not_repeated(tmp_path):
    state = tmp_path / "s.json"
    ins = report.explain([ep("nrf-ping", "nrf_loss_pct", 0, 4, 27, 9)], ONLINE)
    assert len(report.new_alerts(ins, state)) == 1
    assert report.new_alerts(ins, state) == []      # نفس المشكل → ما كنعاودوش


def test_info_does_not_alert(tmp_path):
    ins = report.explain([ep("d", "temp_c", 0, 1, 30, 5)], ONLINE)
    assert ins[0].severity == "info"
    assert report.new_alerts(ins, tmp_path / "s.json") == []


# ---------------------------------------------------------------- collect + ntfy (fake HTTP)
class FakeApi:
    def __init__(self):
        self.calls = []

    def get(self, path, **params):
        self.calls.append((path, params))
        if path == "/api/devices":
            return ONLINE[:2]
        if path.endswith("/latest"):
            dev = path.split("/")[3]
            return {"metrics": {"nrf_loss_pct": {}} if dev == "nrf-ping" else {"cc_rssi_dbm": {}}}
        if params["metric"] == "nrf_loss_pct":
            return {"n": 100, "anomalies": pts([0, 1], 25, 9)}
        return {"n": 12, "anomalies": pts([5], -95, -6)}     # بيانات قليلة → يتلوح


def test_collect_asks_only_for_metrics_the_device_has():
    api = FakeApi()
    devices, eps, cov = report.collect(api, 360, 3.0)
    asked = [(p["device"], p["metric"]) for path, p in api.calls if path == "/api/anomalies"]
    assert asked == [("nrf-ping", "nrf_loss_pct"), ("cc-observer", "cc_rssi_dbm")]
    assert len(eps) == 1 and eps[0].peak == 25
    assert cov == {("nrf-ping", "nrf_loss_pct"): 100, ("cc-observer", "cc_rssi_dbm"): 12}


def test_ntfy_payload():
    got = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            got["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            got["auth"] = self.headers.get("Authorization")
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    ins = report.explain([ep("nrf-ping", "nrf_loss_pct", 0, 4, 80, 9)], ONLINE)
    report.send_ntfy(f"http://127.0.0.1:{srv.server_port}", "lab-test", ins, "tok")
    srv.server_close()
    assert got["body"]["topic"] == "lab-test"
    assert got["body"]["priority"] == 5
    assert "NRF24" in got["body"]["message"]
    assert got["auth"] == "Bearer tok"


def _serve_once(reply: bytes, status: int = 200):
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(status)
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    return srv, seen


def test_ai_summary_sends_facts_and_returns_text():
    srv, seen = _serve_once(json.dumps({"response": "كلشي مزيان."}).encode())
    out = report.ai_summary(f"http://127.0.0.1:{srv.server_port}", "m", "# facts\nNRF24 27%")
    srv.server_close()
    assert out == "كلشي مزيان."
    assert seen["body"]["model"] == "m" and "NRF24 27%" in seen["body"]["prompt"]
    assert seen["body"]["stream"] is False


def test_ai_summary_failure_falls_back_to_none():
    srv, _ = _serve_once(b"oops", status=500)
    assert report.ai_summary(f"http://127.0.0.1:{srv.server_port}", "m", "x") is None
    srv.server_close()
