#!/usr/bin/env python3
"""report.py — المساعد ديال المختبر: كيقرا الـ API، كيلقى شنو وقع، وكيشرحو بالدارجة.

Usage:
    export API_TOKEN=...                       # من platform/server/.env
    python report.py                            # آخر 6 ساعات → Serial + report.md
    python report.py --minutes 60 --out -       # ghir فـ الشاشة
    python report.py --ntfy-url https://ntfy.example.com --ntfy-topic lab-k3x9   # تنبيه للهاتف
    python report.py --ollama http://127.0.0.1:11434 --model llama3.2:3b        # ملخص AI (اختياري)

الفكرة (Hybrid AI):
    1. الوقائع: /api/devices + /api/anomalies (z-score) → "episodes" (فترات غريبة).
    2. الشرح: قواعد بسيطة كتربط episodes ببعضياتهم (NRF24 + Wi-Fi فـ نفس الوقت → تشويش 2.4 GHz).
    3. (اختياري) LLM محلي كيعاود يصيغ الوقائع فـ ملخص قصير — ما كيزيد حتى واقعة.
    4. (اختياري) ntfy: تنبيه للهاتف على المشاكل الجديدة ghir (بلا تكرار).

Python standard library ghir: كيخدم فـ PS4 ولا Oracle ولا cron بلا pip install.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

# metric → (الاسم، الوحدة، الاتجاه الخايب: up / down / both)
METRICS = {
    "nrf_loss_pct":     ("NRF24 loss", "%", "up"),
    "nrf_rtt_ms":       ("NRF24 RTT", "ms", "up"),
    "cc_loss_pct":      ("CC1101 loss", "%", "up"),
    "cc_rssi_dbm":      ("CC1101 signal", "dBm", "down"),
    "cc_noise_dbm":     ("CC1101 noise", "dBm", "up"),
    "wifi_rssi_dbm":    ("Wi-Fi signal", "dBm", "down"),
    "wifi_overlap_aps": ("Wi-Fi overlap", "", "up"),
    "temp_c":           ("الحرارة", "°C", "both"),
    "humidity":         ("الرطوبة", "%", "both"),
}
MIN_POINTS = 30                        # أقل من هادا فـ الـ window = ما نحكموش
EPISODE_GAP = timedelta(minutes=5)     # جوج نقط بعاد بأكثر من هادا = جوج episodes
OVERLAP_SLACK = timedelta(minutes=2)
SEVERITY_ICON = {"crit": "🔴", "warn": "🟡", "info": "🔵"}
SEVERITY_RANK = {"info": 0, "warn": 1, "crit": 2}


# ---------------------------------------------------------------- data
@dataclass
class Episode:
    device: str
    metric: str
    start: datetime
    end: datetime
    n: int
    peak: float
    z: float

    def overlaps(self, other: "Episode") -> bool:
        return (self.start <= other.end + OVERLAP_SLACK and
                other.start <= self.end + OVERLAP_SLACK)

    @property
    def label(self) -> str:
        return METRICS.get(self.metric, (self.metric, "", "both"))[0]

    @property
    def unit(self) -> str:
        return METRICS.get(self.metric, ("", "", ""))[1]


@dataclass
class Insight:
    severity: str            # info / warn / crit
    rule: str
    title: str
    detail: str
    device: str = ""
    start: datetime | None = None
    end: datetime | None = None
    episodes: list = field(default_factory=list)

    @property
    def key(self) -> str:
        """مفتاح ثابت باش ما نعاودوش نفس التنبيه."""
        when = self.start.strftime("%Y-%m-%dT%H") if self.start else "-"
        return f"{self.rule}:{self.device}:{when}"


def parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def bad_direction(metric: str, z: float) -> bool:
    direction = METRICS.get(metric, ("", "", "both"))[2]
    return direction == "both" or (direction == "up" and z > 0) or (direction == "down" and z < 0)


def to_episodes(device: str, metric: str, anomalies: list[dict]) -> list[Episode]:
    """نقط غريبة متقاربة فـ الوقت → episode واحد (فترة)."""
    pts = sorted(((parse_time(a["time"]), a["value"], a["z"]) for a in anomalies
                  if bad_direction(metric, a["z"])), key=lambda p: p[0])
    out: list[Episode] = []
    for t, v, z in pts:
        if out and t - out[-1].end <= EPISODE_GAP:
            e = out[-1]
            e.end, e.n = t, e.n + 1
            if abs(z) > abs(e.z):
                e.peak, e.z = v, z
        else:
            out.append(Episode(device, metric, t, t, 1, v, z))
    return out


# ---------------------------------------------------------------- rules
def fmt_t(t: datetime | None) -> str:
    return t.astimezone().strftime("%H:%M") if t else "?"


def ago(seconds: int) -> str:
    """540 → "9 دقايق" · 60 → "دقيقة" · 7200 → "2 سوايع"."""
    m = max(0, int(seconds)) // 60
    if m < 1:
        return f"{int(seconds)} ثانية"
    if m < 60:
        return "دقيقة" if m == 1 else f"{m} دقايق" if m <= 10 else f"{m} دقيقة"
    h = m // 60
    return "ساعة" if h == 1 else f"{h} سوايع" if h <= 10 else f"{h} ساعة"


def span(eps: list[Episode]) -> tuple[datetime, datetime]:
    return min(e.start for e in eps), max(e.end for e in eps)


def explain(episodes: list[Episode], devices: list[dict],
            coverage: dict[tuple[str, str], int] | None = None) -> list[Insight]:
    """قواعد بسيطة كتحول الوقائع لشرح. كل episode كيتشرح مرة وحدة.

    coverage = {(device, metric): عدد النقط فـ الـ window}. كنستعملوه باش ما نقولوش
    "CC1101 ما تأثرش" إلا كانت عندنا بيانات CC1101 كافية فـ نفس الوقت.
    """
    used: set[int] = set()
    out: list[Insight] = []
    cov = coverage or {}

    def enough(metric: str) -> bool:
        return any(n >= MIN_POINTS for (_, m), n in cov.items() if m == metric)

    def of(metric: str) -> list[Episode]:
        return [e for e in episodes if e.metric == metric]

    def near(e: Episode, metric: str) -> list[Episode]:
        return [o for o in of(metric) if o is not e and o.overlaps(e)]

    # 1. NRF24 loss
    for e in of("nrf_loss_pct"):
        wifi, cc = near(e, "wifi_rssi_dbm"), near(e, "cc_loss_pct")
        rtt = near(e, "nrf_rtt_ms")
        group = [e, *wifi, *cc, *rtt]
        sev = "crit" if e.peak >= 50 else "warn"
        if wifi and not cc:
            cc_note = (" CC1101 (433 MHz) ما تأثرش → المصدر غالباً فـ 2.4 GHz"
                       " (micro-ondes، Wi-Fi، Bluetooth)."
                       if enough("cc_loss_pct") or enough("cc_rssi_dbm") else "")
            w = min(wifi, key=lambda x: x.peak)
            out.append(Insight(sev, "rf24-interference", "تشويش فـ 2.4 GHz",
                               f"NRF24 loss طلع حتى {e.peak:.0f}% و Wi-Fi طاح لـ {w.peak:.0f} dBm"
                               f" فـ نفس الوقت.{cc_note}", e.device, *span(group), group))
        elif cc:
            out.append(Insight(sev, "both-radios", "جوج الراديوهات تأثرو مع بعض",
                               f"NRF24 ({e.peak:.0f}%) و CC1101 ({max(c.peak for c in cc):.0f}%) ضيعو"
                               " packets فـ نفس الوقت → غالباً مشكل فـ المكان: حاجز، تغذية،"
                               " ولا شي حد حرك الأجهزة.", e.device, *span(group), group))
        else:
            extra = f"، و RTT طلع لـ {rtt[0].peak:.1f} ms" if rtt else ""
            out.append(Insight(sev, "nrf-weak", "رابط NRF24 ضعيف",
                               f"Loss وصل {e.peak:.0f}%{extra}. شوف: الـ capacitor، التغذية 3.3V،"
                               " الـ PA (قريب بزاف = تشبع)، ولا الـ channel.",
                               e.device, *span(group), group))
        used.update(id(x) for x in group)

    # 2. CC1101 signal
    for e in of("cc_rssi_dbm"):
        if id(e) in used:
            continue
        noise, loss = near(e, "cc_noise_dbm"), near(e, "cc_loss_pct")
        group = [e, *noise, *loss]
        if noise:
            title, why = "CC1101: ضجيج زايد", "الضجيج طلع وقت ما الإشارة طاحت → تشويش فـ 433 MHz."
        else:
            title = "CC1101: الإشارة ضعافت"
            why = "الضجيج باقي عادي → السبب غالباً المسافة، حاجز، ولا الهوائي (ماشي تشويش)."
        loss_txt = f" Loss وصل {max(x.peak for x in loss):.0f}%." if loss else ""
        out.append(Insight("warn" if loss else "info", "cc-signal", title,
                           f"RSSI طاح لـ {e.peak:.0f} dBm. {why}{loss_txt}",
                           e.device, *span(group), group))
        used.update(id(x) for x in group)

    # 3. CC1101 noise / loss بوحدهم
    for e in of("cc_noise_dbm") + of("cc_loss_pct"):
        if id(e) in used:
            continue
        if e.metric == "cc_noise_dbm":
            out.append(Insight("info", "cc-noise", "CC1101: ضجيج فـ 433 MHz",
                               f"Noise floor طلع لـ {e.peak:.0f} dBm بلا ما يتأثر الرابط.",
                               e.device, e.start, e.end, [e]))
        else:
            out.append(Insight("warn", "cc-loss", "CC1101: packets ضاعو",
                               f"Loss وصل {e.peak:.0f}% بلا تبدل واضح فـ الإشارة ولا الضجيج"
                               " → شوف واش beacon تعاود تشعل (تغذية).",
                               e.device, e.start, e.end, [e]))
        used.add(id(e))

    # 4. Wi-Fi بوحدو
    for e in of("wifi_rssi_dbm") + of("wifi_overlap_aps"):
        if id(e) in used:
            continue
        txt = (f"الإشارة ديال الـ router طاحت لـ {e.peak:.0f} dBm."
               if e.metric == "wifi_rssi_dbm" else
               f"{e.peak:.0f} شبكات كتداخل مع الـ channel ديالنا (أكثر من العادة).")
        out.append(Insight("info", e.metric, "Wi-Fi: تبدل غير عادي", txt,
                           e.device, e.start, e.end, [e]))
        used.add(id(e))

    # 5. الجو
    for e in of("temp_c") + of("humidity"):
        if id(e) in used:
            continue
        way = "طلعت" if e.z > 0 else "هبطت"
        out.append(Insight("info", e.metric, f"{e.label} {way} بسرعة",
                           f"{e.label} {way} لـ {e.peak:.1f}{e.unit} (z = {e.z:+.1f}). باب تحل؟ شمس؟"
                           " ولا شي حد نفخ على الحساس؟", e.device, e.start, e.end, [e]))
        used.add(id(e))

    # 6. أجهزة offline
    for d in devices:
        if not d.get("online"):
            age = d.get("age_s") or 0
            out.append(Insight("crit" if age >= 1800 else "warn", "offline",
                               f"{d['device']} ما كيصيفطش",
                               f"آخر رسالة قبل {ago(age)}. شوف التغذية ولا الـ Wi-Fi.",
                               d["device"]))

    # نقطة وحدة غريبة = ممكن صدفة → ما نتهموش والو
    for i in out:
        if i.episodes and sum(e.n for e in i.episodes) < 2:
            i.severity = "info"
            i.detail += " ⚠️ نقطة وحدة ghir → ممكن صدفة، تسنا واش تعاود."
    out.sort(key=lambda i: (-SEVERITY_RANK[i.severity], i.start or datetime.max.replace(tzinfo=timezone.utc)))
    return out


# ---------------------------------------------------------------- render
def render(insights: list[Insight], episodes: list[Episode], devices: list[dict],
           minutes: int, now: datetime, ai_summary: str | None = None, ai_model: str = "",
           thin: list[tuple[str, str, int]] | None = None) -> str:
    worst = max((SEVERITY_RANK[i.severity] for i in insights), default=-1)
    status = {-1: "🟢 كلشي مزيان", 0: "🔵 ملاحظات صغار", 1: "🟡 كاين شي حاجة تشوفها",
              2: "🔴 خاصك تدخل"}[worst]
    lines = [f"# 🤖 Lab Report — {now.astimezone():%Y-%m-%d %H:%M}",
             "", f"**الحالة:** {status} · آخر {minutes // 60 or minutes} "
             f"{'ساعات' if minutes >= 60 else 'دقيقة'} · {len(devices)} أجهزة", ""]
    if ai_summary:
        lines += [f"## 🧠 ملخص AI ({ai_model})", "", ai_summary.strip(), "",
                  "> الملخص كتبو LLM من الوقائع لتحت. ملي يختالف معاهم، الوقائع هي الصح.", ""]
    lines += ["## 🔎 شنو وقع؟", ""]
    if not insights:
        lines += ["ما كاين والو غريب. 🎉", ""]
    for i in insights:
        when = f" · {fmt_t(i.start)}–{fmt_t(i.end)}" if i.start else ""
        dev = f" · `{i.device}`" if i.device else ""
        lines += [f"- {SEVERITY_ICON[i.severity]} **{i.title}**{dev}{when}  ", f"  {i.detail}"]
    lines += ["", "## ⚖️ حدود التحليل", "",
              "- هادو **فرضيات** من الأرقام (z-score + قواعد)، ماشي حقائق. تأكد بعينيك قبل ما تبدل شي حاجة.",
              f"- قياس فيه أقل من {MIN_POINTS} نقطة فـ الـ window = ما كنحكموش عليه."]
    for dev, metric, n in thin or []:
        lines.append(f"- 🔘 `{dev}` · {METRICS.get(metric, (metric,))[0]}: {n} نقطة ghir → بيانات قليلة")
    lines += ["", "## 📟 الأجهزة", "", "| الجهاز | الحالة | آخر رسالة |", "|---|---|---|"]
    for d in devices:
        lines.append(f"| `{d['device']}` | {'🟢 online' if d.get('online') else '🔴 offline'} "
                     f"| قبل {ago(d.get('age_s') or 0)} |")
    if episodes:
        lines += ["", "## 📊 الفترات الغريبة (z-score)", "",
                  "| الجهاز | القياس | من | حتى | نقط | الذروة | z |", "|---|---|---|---|---|---|---|"]
        for e in sorted(episodes, key=lambda x: x.start):
            lines.append(f"| `{e.device}` | {e.label} | {fmt_t(e.start)} | {fmt_t(e.end)} | {e.n} "
                         f"| {e.peak:.1f} {e.unit} | {e.z:+.1f} |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- I/O
class Api:
    def __init__(self, base: str, token: str, timeout: float = 10):
        self.base, self.token, self.timeout = base.rstrip("/"), token, timeout

    def get(self, path: str, **params):
        url = f"{self.base}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.load(r)


def collect(api, minutes: int, z: float):
    """→ (devices, episodes, coverage). Metric بـ < MIN_POINTS نقطة ما كيعطي حتى episode."""
    devices = api.get("/api/devices")
    episodes: list[Episode] = []
    coverage: dict[tuple[str, str], int] = {}
    for d in devices:
        try:
            latest = api.get(f"/api/devices/{d['device']}/latest")["metrics"]
        except urllib.error.HTTPError as e:
            if e.code == 404:          # ما عندو حتى بيانات ليوم
                continue
            raise
        for metric in METRICS:
            if metric not in latest:
                continue
            res = api.get("/api/anomalies", device=d["device"], metric=metric,
                          minutes=max(10, minutes), z=z)
            n = int(res.get("n") or 0)
            coverage[(d["device"], metric)] = n
            if n >= MIN_POINTS:
                episodes += to_episodes(d["device"], metric, res.get("anomalies", []))
    return devices, episodes, coverage


def post_json(url: str, payload: dict, headers: dict | None = None, timeout: float = 30) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    return json.loads(body) if body else {}


def ai_summary(ollama: str, model: str, report_md: str) -> str | None:
    prompt = ("نتا مساعد ديال مختبر إلكترونيات فالدار. هادو الوقائع ديال اليوم:\n\n"
              f"{report_md}\n\n"
              "لخصهم فـ 3 جمل قصار بالدارجة المغربية: شنو أهم حاجة وقعات، علاش (حسب الوقائع)،"
              " وشنو نديرو. ما تزيد حتى رقم ولا واقعة ماشي مكتوبة فوق."
              " استعمل 'غالباً' و'ممكن'، ماشي 'أكيد': هادو فرضيات.")
    try:
        return post_json(f"{ollama.rstrip('/')}/api/generate",
                         {"model": model, "prompt": prompt, "stream": False},
                         timeout=120).get("response")
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        print(f"⚠️ Ollama ما جاوبش ({e}) → التقرير بلا ملخص AI", file=sys.stderr)
        return None


def new_alerts(insights: list[Insight], state_file: Path, min_severity: str = "warn") -> list[Insight]:
    """ghir المشاكل الجديدة (≥ min_severity) اللي ما تنبهناش عليهم قبل."""
    try:
        seen = json.loads(state_file.read_text())
    except (FileNotFoundError, ValueError):
        seen = []
    fresh = [i for i in insights
             if SEVERITY_RANK[i.severity] >= SEVERITY_RANK[min_severity] and i.key not in seen]
    if fresh:
        seen = (seen + [i.key for i in fresh])[-500:]
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(seen))
    return fresh


def send_ntfy(base: str, topic: str, alerts: list[Insight], token: str = "") -> None:
    worst = max(alerts, key=lambda i: SEVERITY_RANK[i.severity])
    msg = "\n".join(f"{SEVERITY_ICON[i.severity]} {i.title}: {i.detail}" for i in alerts)
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    post_json(base.rstrip("/") + "/", {
        "topic": topic,
        "title": f"🧪 المختبر: {len(alerts)} تنبيه",
        "message": msg[:3900],
        "priority": 5 if worst.severity == "crit" else 4,
        "tags": ["rotating_light" if worst.severity == "crit" else "warning"],
    }, headers)


# ---------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Lab report: anomalies → شرح بالدارجة (+ تنبيه)")
    ap.add_argument("--api", default=os.environ.get("LAB_API", "http://127.0.0.1:8000"))
    ap.add_argument("--minutes", type=int, default=360)
    ap.add_argument("--z", type=float, default=3.0)
    ap.add_argument("--out", default="report.md", help="'-' = ghir الشاشة")
    ap.add_argument("--ollama", default=os.environ.get("OLLAMA_URL", ""))
    ap.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", "llama3.2:3b"))
    ap.add_argument("--ntfy-url", default=os.environ.get("NTFY_URL", ""))
    ap.add_argument("--ntfy-topic", default=os.environ.get("NTFY_TOPIC", ""))
    ap.add_argument("--state", type=Path,
                    default=Path(os.environ.get("LAB_REPORT_STATE",
                                                Path.home() / ".cache/lab-report/alerted.json")))
    args = ap.parse_args(argv)

    token = os.environ.get("API_TOKEN", "")
    if not token:
        print("❌ API_TOKEN خاوي. خودو من platform/server/.env", file=sys.stderr)
        return 2
    try:
        devices, episodes, coverage = collect(Api(args.api, token), args.minutes, args.z)
    except urllib.error.HTTPError as e:
        print(f"❌ API: HTTP {e.code} (token غالط؟)", file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print(f"❌ ما قدرتش نوصل لـ {args.api}: {e.reason}", file=sys.stderr)
        return 1

    insights = explain(episodes, devices, coverage)
    thin = sorted((d, m, n) for (d, m), n in coverage.items() if n < MIN_POINTS)
    now = datetime.now(timezone.utc)
    md = render(insights, episodes, devices, args.minutes, now, thin=thin)
    if args.ollama:
        summary = ai_summary(args.ollama, args.model, md)
        if summary:
            md = render(insights, episodes, devices, args.minutes, now, summary, args.model, thin)

    print(md)
    if args.out != "-":
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"→ {args.out}", file=sys.stderr)

    if args.ntfy_url and args.ntfy_topic:
        fresh = new_alerts(insights, args.state)
        if fresh:
            try:
                send_ntfy(args.ntfy_url, args.ntfy_topic, fresh, os.environ.get("NTFY_TOKEN", ""))
                print(f"📱 تصيفطو {len(fresh)} تنبيه", file=sys.stderr)
            except urllib.error.URLError as e:
                print(f"⚠️ ntfy: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
