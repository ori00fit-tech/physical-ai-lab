#!/usr/bin/env python3
"""hw_check.py — كيحكم على اختبارات Hardware Validation من البيانات الحقيقية ف المنصة.

Usage:
    export API_TOKEN=$(grep ^API_TOKEN platform/server/.env | cut -d= -f2)
    python tools/hw_check.py 1                      # ESP32 × 3 online؟
    python tools/hw_check.py 2 --minutes 10         # NRF24 loss < 5%؟
    python tools/hw_check.py 4 --label "1 m"        # CC1101 SNR (عاود بـ --label "ورا الحيط")
    python tools/hw_check.py all --journal          # كلشي + الدليل فـ journal/hardware-tests/<اليوم>.md

الاختبارات (نفس الأرقام ديال docs/HARDWARE-VALIDATION.md):
    1 devices · 2 nrf · 3 interference · 4 cc1101 · 5 band-scan (يدوي)
    6 wifi · 7 logic-analyzer (يدوي) · 8 server

النتيجة: ✅ PASS · ❌ FAIL · 📝 MANUAL (خاصك تقارن بعينيك) · ⏳ NO DATA
Exit code: 1 إلا كان شي FAIL. Python standard library ghir.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEVICES = "nrf-ping,cc-observer,wifi-obs"

# معايير النجاح (هي اللي فـ docs/HARDWARE-VALIDATION.md)
NRF_MAX_LOSS = 5.0          # %
CC_MIN_SNR = 20.0           # dB
SPIKE_MIN = 10.0            # % فوق الـ baseline = تشويش واضح
RAM_MAX_MB = 1024           # الـ stack كامل على Oracle
MIN_POINTS = 5

ICON = {"PASS": "✅", "FAIL": "❌", "MANUAL": "📝", "NODATA": "⏳"}


@dataclass
class Result:
    num: str
    name: str
    status: str                       # PASS / FAIL / MANUAL / NODATA
    summary: str
    rows: list[tuple[str, str]] = field(default_factory=list)   # (القياس، القيمة)
    hint: str = ""


# ---------------------------------------------------------------- API
class Api:
    def __init__(self, base: str, token: str, timeout: float = 10):
        self.base, self.token, self.timeout = base.rstrip("/"), token, timeout

    def get(self, path: str, **params):
        url = f"{self.base}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.load(r)


def series(api, device: str, metric: str, minutes: int) -> list[float]:
    try:
        res = api.get("/api/telemetry", device=device, metric=metric, minutes=minutes)
    except urllib.error.HTTPError as e:
        if e.code in (404, 422):
            return []
        raise
    return [float(p["value"]) for p in res.get("points", [])]


def fmt(vals: list[float], unit: str = "") -> str:
    if not vals:
        return "—"
    return (f"avg {statistics.fmean(vals):.1f}{unit} · min {min(vals):.1f} · max {max(vals):.1f}"
            f" · n={len(vals)}")


# ---------------------------------------------------------------- checks
def check_devices(api, a) -> Result:
    want = [d.strip() for d in a.devices.split(",") if d.strip()]
    have = {d["device"]: d for d in api.get("/api/devices")}
    rows, bad = [], []
    for dev in want:
        d = have.get(dev)
        if d is None:
            rows.append((dev, "ما عمرو تصل"))
            bad.append(dev)
        else:
            on = d.get("online")
            rows.append((dev, f"{'🟢 online' if on else '🔴 offline'} · آخر رسالة قبل {d.get('age_s')} s"))
            if not on:
                bad.append(dev)
    if bad:
        return Result("1", "ESP32 → MQTT", "FAIL", f"ما خدامينش: {', '.join(bad)}", rows,
                      "شوف secrets.h (Wi-Fi + password ديال add-device.sh) و Serial Monitor")
    return Result("1", "ESP32 → MQTT", "PASS", f"{len(want)}/{len(want)} online", rows)


def check_nrf(api, a) -> Result:
    loss = series(api, a.nrf, "nrf_loss_pct", a.minutes)
    rtt = series(api, a.nrf, "nrf_rtt_ms", a.minutes)
    rows = [("nrf_loss_pct", fmt(loss, "%")), ("nrf_rtt_ms", fmt(rtt, " ms"))]
    if rtt and len(rtt) > 1:
        rows.append(("RTT jitter (stdev)", f"{statistics.pstdev(rtt):.2f} ms"))
    if len(loss) < MIN_POINTS:
        return Result("2", "NRF24 packet loss", "NODATA", f"{len(loss)} نقطة ghir فـ {a.minutes} د", rows,
                      "خلي ping و pong خدامين على 1 m وعاود")
    avg = statistics.fmean(loss)
    ok = avg < NRF_MAX_LOSS
    return Result("2", "NRF24 packet loss", "PASS" if ok else "FAIL",
                  f"loss متوسط {avg:.1f}% ({'<' if ok else '≥'} {NRF_MAX_LOSS:.0f}%)", rows,
                  "" if ok else "capacitor 10µF؟ PA قريب بزاف (جرب --pa low)؟ بدل الـ channel")


def check_interference(api, a) -> Result:
    loss = series(api, a.nrf, "nrf_loss_pct", a.minutes)
    if len(loss) < MIN_POINTS * 2:
        return Result("3", "NRF24 + micro-ondes", "NODATA", f"{len(loss)} نقطة ghir", [],
                      f"شعل الـ micro-ondes 2 د وسط آخر {a.minutes} د، ومن بعد عاود")
    base = statistics.median(loss)
    peak = max(loss)
    tail = loss[-3:]
    recovered = statistics.fmean(tail) < base + SPIKE_MIN / 2
    rows = [("baseline (median)", f"{base:.1f}%"), ("peak", f"{peak:.1f}%"),
            ("آخر 3 نقط", f"{statistics.fmean(tail):.1f}%")]
    found = lab_report_saw_interference(api, a.minutes)
    if found is not None:
        rows.append(("Lab Report", "قال 'تشويش فـ 2.4 GHz' ✅" if found else "ما لقاش التشويش ❌"))
    spike = peak - base >= SPIKE_MIN
    ok = spike and recovered and found is not False
    why = []
    if not spike:
        why.append(f"ما كاينش pic ≥ {SPIKE_MIN:.0f}% فوق الـ baseline")
    if not recovered:
        why.append("الـ loss ما رجعش للعادي")
    if found is False:
        why.append("Lab Report ما ربطش الحدث")
    return Result("3", "NRF24 + micro-ondes", "PASS" if ok else "FAIL",
                  "pic واضح ورجع للعادي" if ok else " · ".join(why), rows,
                  "" if ok else "قرب الـ micro-ondes من nrf-ping (1 m)، وخلي wifi-obs شاعل")


def lab_report_saw_interference(api, minutes: int):
    """None = ما قدرناش نشغلو Lab Report. True/False = لقا rf24-interference ولا لا."""
    sys.path.insert(0, str(ROOT / "04-ai-hybrid" / "02-lab-report"))
    try:
        import report  # noqa: PLC0415
        devices, episodes, coverage = report.collect(api, max(minutes, 30), 3.0)
        return any(i.rule == "rf24-interference" for i in report.explain(episodes, devices, coverage))
    except Exception:          # noqa: BLE001 — اختياري، ما نطيحوش الاختبار بسبابو
        return None
    finally:
        sys.path.pop(0)


def check_cc(api, a) -> Result:
    snr = series(api, a.cc, "cc_snr_db", a.minutes)
    rows = [("cc_snr_db", fmt(snr, " dB")),
            ("cc_rssi_dbm", fmt(series(api, a.cc, "cc_rssi_dbm", a.minutes), " dBm")),
            ("cc_noise_dbm", fmt(series(api, a.cc, "cc_noise_dbm", a.minutes), " dBm")),
            ("cc_loss_pct", fmt(series(api, a.cc, "cc_loss_pct", a.minutes), "%"))]
    name = f"CC1101 RSSI/SNR{f' ({a.label})' if a.label else ''}"
    if len(snr) < MIN_POINTS:
        return Result("4", name, "NODATA", f"{len(snr)} نقطة ghir", rows,
                      "beacon شاعل؟ observer متصل؟ (pio device monitor)")
    avg = statistics.fmean(snr)
    if a.label and a.label.strip().lower() not in ("1 m", "1m"):
        # ورا الحيط: ما كاينش عتبة، كنقارنو مع run ديال 1 m فـ الـ journal
        return Result("4", name, "MANUAL", f"SNR متوسط {avg:.1f} dB · قارنو مع run ديال 1 m", rows)
    ok = avg >= CC_MIN_SNR
    return Result("4", name, "PASS" if ok else "FAIL",
                  f"SNR متوسط {avg:.1f} dB ({'≥' if ok else '<'} {CC_MIN_SNR:.0f})", rows,
                  "" if ok else "الهوائي مركب؟ (17.3 cm) · جوج modules على نفس التردد؟")


def check_scan(api, a) -> Result:
    return Result("5", "CC1101 band scan", "MANUAL",
                  "فـ Serial ديال observer: كتب `s` مرة والـ beacon شاعل، ومرة طافي", [],
                  "الدليل: screenshot ديال جوج scans → pic فـ 433.92 ghir ملي شاعل")


def check_wifi(api, a) -> Result:
    own = series(api, a.wifi, "wifi_own_ch", a.minutes)
    rssi = series(api, a.wifi, "wifi_rssi_dbm", a.minutes)
    best = series(api, a.wifi, "wifi_best_ch", a.minutes)
    aps = series(api, a.wifi, "wifi_ap_count", a.minutes)
    rows = [("channel ديالنا", f"{own[-1]:.0f}" if own else "—"),
            ("أحسن channel (1/6/11)", f"{best[-1]:.0f}" if best else "—"),
            ("wifi_rssi_dbm", fmt(rssi, " dBm")),
            ("شبكات الجيران", f"{aps[-1]:.0f}" if aps else "—")]
    if not rssi:
        return Result("6", "Wi-Fi Observatory", "NODATA", "ما كاين حتى scan", rows,
                      "wifi-obs متصل بالـ Wi-Fi؟ (بلا اتصال ما كيعطيش RSSI)")
    return Result("6", "Wi-Fi Observatory", "MANUAL",
                  "قارن مع صفحة الـ router (channel) و app فـ الهاتف (RSSI ±5 dB)", rows)


def check_logic(api, a) -> Result:
    return Result("7", "Logic Analyzer (SPI)", "MANUAL",
                  "PulseView: SCK/MOSI/MISO/CSN + decoder SPI على NRF24 ولا CC1101", [],
                  "الدليل: screenshot فيه commands مفكوكين")


def docker_ram_mb() -> float | None:
    if not shutil.which("docker"):
        return None
    try:
        out = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}"],
                             capture_output=True, text=True, timeout=30).stdout
    except (subprocess.SubprocessError, OSError):
        return None
    total = 0.0
    units = {"kib": 1 / 1024, "mib": 1, "gib": 1024, "kb": 1 / 1000, "mb": 1, "gb": 1000, "b": 1 / 2**20}
    for line in out.splitlines():
        used = line.split("/")[0].strip().lower()
        for u in sorted(units, key=len, reverse=True):
            if used.endswith(u):
                try:
                    total += float(used[: -len(u)]) * units[u]
                except ValueError:
                    pass
                break
    return total if out.strip() else None


def check_server(api, a) -> Result:
    st = api.get("/api/stats")
    tel = st.get("tables", {}).get("telemetry", {})
    rows = [("DB", f"{st.get('db_mb')} MB"), ("telemetry rows", str(tel.get("rows"))),
            ("أقدم نقطة", str(tel.get("oldest") or "—")[:16])]
    ram = docker_ram_mb()
    if ram is None:
        rows.append(("RAM (docker)", "— (شغل هاد الأداة على السيرفر)"))
        return Result("8", "Server (Oracle)", "MANUAL", "API خدام · RAM ما تقاسش من هنا", rows,
                      "عاود كل نهار لمدة 7 أيام، على السيرفر نيت")
    rows.append(("RAM (docker، المجموع)", f"{ram:.0f} MB"))
    ok = ram < RAM_MAX_MB
    return Result("8", "Server (Oracle)", "PASS" if ok else "FAIL",
                  f"RAM {ram:.0f} MB ({'<' if ok else '≥'} {RAM_MAX_MB} MB) · عاود كل نهار 7 أيام", rows)


CHECKS = {"1": check_devices, "2": check_nrf, "3": check_interference, "4": check_cc,
          "5": check_scan, "6": check_wifi, "7": check_logic, "8": check_server}


def mark_synthetic(results: list[Result], a) -> list[Result]:
    """أجهزة sim-* = بيانات مصنوعة → ✅ PASS ماشي دليل (docs/DATA-QUALITY.md)."""
    used = {"1": a.devices.split(","), "2": [a.nrf], "3": [a.nrf], "4": [a.cc], "6": [a.wifi]}
    for r in results:
        sims = [d.strip() for d in used.get(r.num, []) if d.strip().startswith("sim-")]
        if sims and r.status == "PASS":
            r.status = "MANUAL"
            r.summary = f"🧪 synthetic ({', '.join(sims)}): ماشي دليل · {r.summary}"
    return results


# ---------------------------------------------------------------- output
def render(results: list[Result], now: datetime) -> str:
    lines = [f"## 🔧 Hardware Validation — {now:%H:%M}", "",
             "| # | الاختبار | النتيجة | |", "|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r.num} | {r.name} | {ICON[r.status]} {r.status} | {r.summary} |")
    for r in results:
        if r.rows or r.hint:
            lines += ["", f"**#{r.num} {r.name}**"]
            lines += [f"- {k}: {v}" for k, v in r.rows]
            if r.hint:
                lines.append(f"- 💡 {r.hint}")
    return "\n".join(lines) + "\n"


def append_journal(md: str, now: datetime, journal_dir: Path) -> Path:
    path = journal_dir / f"{now:%Y-%m-%d}.md"
    journal_dir.mkdir(parents=True, exist_ok=True)
    head = "" if path.exists() else f"# {now:%Y-%m-%d}\n"
    with path.open("a", encoding="utf-8") as f:
        f.write(f"{head}\n{md}")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Hardware Validation من البيانات الحقيقية")
    ap.add_argument("tests", nargs="+", help="1..8 ولا all")
    ap.add_argument("--api", default=os.environ.get("LAB_API", "http://127.0.0.1:8000"))
    ap.add_argument("--minutes", type=int, default=10)
    ap.add_argument("--devices", default=DEFAULT_DEVICES)
    ap.add_argument("--nrf", default="nrf-ping")
    ap.add_argument("--cc", default="cc-observer")
    ap.add_argument("--wifi", default="wifi-obs")
    ap.add_argument("--label", default="", help="مثلاً '1 m' ولا 'ورا الحيط' (اختبار 4)")
    ap.add_argument("--journal", action="store_true", help="زيد النتيجة لـ journal/hardware-tests/<اليوم>.md")
    ap.add_argument("--journal-dir", type=Path, default=ROOT / "journal" / "hardware-tests")
    a = ap.parse_args(argv)

    nums = list(CHECKS) if "all" in a.tests else a.tests
    unknown = [n for n in nums if n not in CHECKS]
    if unknown:
        print(f"❌ ما كاينش اختبار {', '.join(unknown)} (1..8 ولا all)", file=sys.stderr)
        return 2
    token = os.environ.get("API_TOKEN", "")
    if not token:
        print("❌ API_TOKEN خاوي. خودو من platform/server/.env", file=sys.stderr)
        return 2

    api = Api(a.api, token)
    try:
        results = [CHECKS[n](api, a) for n in nums]
    except urllib.error.HTTPError as e:
        print(f"❌ API: HTTP {e.code} (token غالط؟)", file=sys.stderr)
        return 2
    except urllib.error.URLError as e:
        print(f"❌ ما قدرتش نوصل لـ {a.api}: {e.reason}", file=sys.stderr)
        return 2

    results = mark_synthetic(results, a)
    now = datetime.now()
    md = render(results, now)
    print(md)
    if a.journal:
        print(f"→ {append_journal(md, now, a.journal_dir)}", file=sys.stderr)
    return 1 if any(r.status == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
