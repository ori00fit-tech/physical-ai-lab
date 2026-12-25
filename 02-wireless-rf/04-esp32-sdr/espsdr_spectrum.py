#!/usr/bin/env python3
"""espsdr_spectrum.py — طيف 2.4 GHz من ESP32 فيه firmware ديال ESP-SDR → CSV.

كتبناه من الـ protocol المنشور ديال ESP-SDR (docs/protocol.md و docs/spectrum.md)،
بلا ما ننقلو حتى سطر من الكود ديالهم (GPL). هاد الملف = MIT بحال باقي المختبر.

Usage:
    pip install pyserial
    python espsdr_spectrum.py --port /dev/ttyUSB0 --info            # واش كيجاوب؟
    python espsdr_spectrum.py --port /dev/ttyUSB0 --out wifi.csv    # sweep 2.4 GHz
    python espsdr_spectrum.py --port /dev/ttyUSB0 --gain <i> --out …  # gain ثابت (للمقارنة)
    python espsdr_spectrum.py --port /dev/ttyUSB0 --switch-1m …      # bridge كيضيع bytes فـ 2 Mbaud

شنو كيتخزن (الخصوصية):
    ghir **القدرة** لكل تردد (متوسط + max)، مجمعة على بزاف ديال الـ FFTs.
    ما كنخزنوش I/Q خام، وما كنفكو (demodulate) حتى إشارة. = SAFETY.md
القيم بـ dB **نسبية** (ماشي dBm، الـ gain ماشي معاير).
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import os
import struct
import sys
import time
import zlib
from dataclasses import dataclass, field

FRAME_MAGIC = b"SPC1"
HEADER = struct.Struct("<4sIQIHBBHBB")        # 28 bytes (spectrum.md)
assert HEADER.size == 28
# مراكز الـ sweep: 40 MS/s = 40 MHz لكل لقطة → 3 لقطات كيغطيو 2402–2482 MHz (Wi-Fi 1–13)
DEFAULT_CENTERS = (2422, 2442, 2462)
EDGE_TRIM = 0.1                                # نحيدو 10% من كل جنب (filter roll-off)


def wifi_channel_center(ch: int) -> int:
    return 2407 + 5 * ch                       # ch 1 = 2412 MHz … ch 13 = 2472 MHz


# ---------------------------------------------------------------- frames
@dataclass
class Frame:
    seq: int
    ffts: int
    flags: int
    db_mult: int
    codes: bytes

    @property
    def gaps(self) -> bool:
        return bool(self.flags & 0b1000)


def parse_frame(buf: bytes) -> Frame:
    """frame كامل (header + bins + CRC) → Frame. ValueError إلا CRC ولا magic غالطين."""
    if len(buf) < HEADER.size + 4:
        raise ValueError("frame قصير")
    magic, seq, _first, _span, ffts, flags, _gain, _drops, log2_bins, db_mult = HEADER.unpack_from(buf)
    if magic != FRAME_MAGIC:
        raise ValueError("magic غالط")
    n = 1 << log2_bins
    end = HEADER.size + n
    if len(buf) != end + 4:
        raise ValueError(f"طول غالط: {len(buf)} ≠ {end + 4}")
    (crc,) = struct.unpack_from("<I", buf, end)
    if zlib.crc32(buf[:end]) & 0xFFFFFFFF != crc:
        raise ValueError("CRC غالط")
    return Frame(seq, ffts, flags, db_mult or 2, bytes(buf[HEADER.size:end]))


def bin_freqs_mhz(center_mhz: float, rate_hz: int, n: int) -> list[float]:
    """Natural FFT order: 0 … N/2−1 = فوق المركز، N/2 … N−1 = تحت المركز."""
    step = rate_hz / n / 1e6
    return [center_mhz + (k if k < n // 2 else k - n) * step for k in range(n)]


@dataclass
class Accumulator:
    """قدرة لكل bin: مجموع (بـ linear) + max، باش المتوسط يكون صحيح."""
    freqs: list[float]
    lin_sum: list[float] = field(default_factory=list)
    db_max: list[float] = field(default_factory=list)
    frames: int = 0
    ffts: int = 0
    gaps: bool = False

    def __post_init__(self):
        self.lin_sum = [0.0] * len(self.freqs)
        self.db_max = [-1e9] * len(self.freqs)

    def add(self, f: Frame) -> None:
        if len(f.codes) != len(self.freqs):
            raise ValueError("عدد الـ bins تبدل")
        for i, c in enumerate(f.codes):
            db = c / f.db_mult
            self.lin_sum[i] += 10 ** (db / 10)
            self.db_max[i] = max(self.db_max[i], db)
        self.frames += 1
        self.ffts += f.ffts
        self.gaps |= f.gaps

    def rows(self, trim: float = EDGE_TRIM):
        """(freq, mean_db, max_db) مرتبين، بلا الأطراف."""
        if not self.frames:
            return []
        import math
        n = len(self.freqs)
        lo, hi = min(self.freqs), max(self.freqs)
        cut = (hi - lo) * trim
        out = []
        for i in sorted(range(n), key=lambda i: self.freqs[i]):
            f = self.freqs[i]
            if f < lo + cut or f > hi - cut:
                continue
            out.append((f, 10 * math.log10(self.lin_sum[i] / self.frames), self.db_max[i]))
        return out


# ---------------------------------------------------------------- device
class EspSdr:
    """Client صغير للـ protocol ديال ESP-SDR (سطر = command، جواب = سطر + binary)."""

    def __init__(self, port, timeout: float = 3.0):
        self.port = port            # pyserial Serial ولا أي حاجة فيها read/write/readline
        self.timeout = timeout

    def _readline(self) -> str:
        line = self.port.readline()
        if not line:
            raise TimeoutError("ما جاوبش (baud غالط؟ firmware ماشي ESP-SDR؟)")
        return line.decode("ascii", "replace").strip()

    def cmd(self, text: str) -> str:
        self.port.write((text + "\n").encode())
        reply = self._readline()
        if reply.startswith("ERR"):
            raise RuntimeError(f"{text} → {reply}")
        return reply

    def sync(self) -> None:
        """الـ board يقدر يتعاود يشعل ملي كنحلو الـ port → نلوحو كلشي حتى الـ nonce."""
        nonce = f"lab{int(time.time() * 1000) % 1000000}"
        self.port.write(f"SYNC {nonce}\n".encode())
        deadline = time.monotonic() + self.timeout * 2
        while time.monotonic() < deadline:
            line = self.port.readline()
            if line.strip() == f"SYNC {nonce}".encode():
                return
        raise TimeoutError("SYNC ما رجعش")

    def switch_baud(self, baud: int = 1_000_000) -> None:
        """BAUD 1000000: الجواب كيجي بالسرعة القديمة، من بعد كلشي بالجديدة (session ghir)."""
        reply = self.cmd(f"BAUD {baud}")
        if reply != f"OK BAUD {baud}":
            raise RuntimeError(f"BAUD → {reply}")
        time.sleep(0.05)
        self.port.baudrate = baud
        self.sync()

    def set_gain(self, index: int | None) -> str:
        """None = AGC ديال الـ hardware (كيتبدل بين snapshots). رقم = gain ثابت (index ماشي dB)."""
        return self.cmd("GAIN HARDWARE" if index is None else f"GAIN MANUAL {index}")

    def info(self) -> dict:
        out = {"info": self.cmd("INFO")}
        for q in ("LIMITS?", "SPECINFO?", "VERSION?", "TRANSPORT?"):
            try:
                out[q] = self.cmd(q)
            except RuntimeError as e:
                out[q] = str(e)
        return out

    def pick_profile(self, rate_hz: int, bins: int) -> list[int]:
        """[rate_hz, rate_code, bins, stride, units, (continuous)] من SPECINFO?"""
        reply = self.cmd("SPECINFO?")
        info = json.loads(reply.split(" ", 1)[1])
        profiles = info["profiles"]
        for p in profiles:
            if p[0] == rate_hz and p[2] == bins:
                return p
        have = sorted({(p[0] // 1_000_000, p[2]) for p in profiles})
        raise RuntimeError(f"ما كاينش profile {rate_hz // 1_000_000} MS/s × {bins} bins. كاين: {have}")

    def spectrum(self, center_mhz: int, profile: list[int], ms: int, detector: int = 0) -> Accumulator:
        _rate_hz, rate_code, bins, stride, units = profile[:5]
        self.cmd(f"FREQ {center_mhz}")
        start = self.cmd(f"SPEC {ms} {stride} {units} {detector} {rate_code} {bins}")
        parts = start.split()
        if parts[0] != "SPEC":
            raise RuntimeError(f"جواب غريب: {start}")
        n = int(parts[1])
        acc = Accumulator(bin_freqs_mhz(center_mhz, int(parts[2]), n))
        frame_len = HEADER.size + n + 4
        while True:
            head = self._read_exact(4)
            if head == FRAME_MAGIC:
                buf = head + self._read_exact(frame_len - 4)
                try:
                    acc.add(parse_frame(buf))
                except ValueError:
                    pass                                   # frame خايب → نلوحوه (CRC)
            elif head == b"SPEC":
                end = (head + self.port.readline()).decode("ascii", "replace").split()
                if end[0] != "SPECEND":
                    raise RuntimeError(f"نهاية غريبة: {end}")
                if end[1] != "0":
                    raise RuntimeError(f"SPECEND status {end[1]}")
                return acc
            else:
                raise RuntimeError(f"stream تخلط ({head!r}): عاود الاتصال")

    def _read_exact(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self.port.read(n - len(buf))
            if not chunk:
                raise TimeoutError("الـ stream تقطع")
            buf += chunk
        return buf


# ---------------------------------------------------------------- analysis
def per_channel(rows, width_mhz: float = 20.0) -> list[tuple[int, float, float]]:
    """(channel, mean_db, max_db): القدرة فـ 20 MHz حول كل channel ديال Wi-Fi."""
    import math
    out = []
    for ch in range(1, 14):
        c = wifi_channel_center(ch)
        sel = [(r[2], r[3]) for r in rows if abs(r[1] - c) <= width_mhz / 2]
        if not sel:
            continue
        mean = 10 * math.log10(sum(10 ** (m / 10) for m, _ in sel) / len(sel))
        out.append((ch, round(mean, 1), round(max(x for _, x in sel), 1)))
    return out


CSV_COLUMNS = ["timestamp", "label", "freq_mhz", "center_mhz", "power_db_mean", "power_db_max",
               "gain", "rate_hz", "fft_bins", "ffts", "samples", "gaps", "fw_version"]
# row = (timestamp, freq, mean, max, center, ffts, gaps)  — باقي الأعمدة من meta (نفسهم لـ sweep كامل)


def firmware_version(dev: EspSdr) -> str:
    """VERSION? → {json}. ما كنعرفوش الـ keys بالضبط → كنقلبو على المعروفين، وإلا الـ JSON كامل."""
    try:
        reply = dev.cmd("VERSION?")
    except (RuntimeError, TimeoutError):
        return "unknown"
    body = reply.split(" ", 1)[1] if " " in reply else reply
    try:
        data = json.loads(body)
    except ValueError:
        return body[:80]
    for k in ("version", "describe", "git", "revision", "commit"):
        if isinstance(data, dict) and data.get(k):
            return str(data[k])[:80]
    return json.dumps(data, separators=(",", ":"))[:80]


def write_csv(path: str, rows, meta: dict) -> None:
    """سطر = قياس كامل قابل للتكرار: وقت، تردد، gain، عدد الـ samples، firmware، label."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("# " + json.dumps(meta, ensure_ascii=False) + "\n")
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for ts, fr, m, x, center, ffts, gaps in rows:
            w.writerow([ts, meta.get("label", ""), f"{fr:.3f}", center, f"{m:.2f}", f"{x:.2f}",
                        meta.get("gain", "AGC"), meta["rate_hz"], meta["bins"], ffts,
                        ffts * meta["bins"], int(gaps), meta.get("fw_version", "unknown")])


def sweep(dev: EspSdr, centers, rate_hz: int, bins: int, ms: int) -> tuple[list, dict]:
    profile = dev.pick_profile(rate_hz, bins)
    rows, meta = [], {"rate_hz": rate_hz, "bins": bins, "ms_per_center": ms, "centers": {}}
    for c in centers:
        ts = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        acc = dev.spectrum(c, profile, ms)
        meta["centers"][c] = {"time": ts, "frames": acc.frames, "ffts": acc.ffts, "gaps": acc.gaps}
        rows += [(ts, f, m, x, c, acc.ffts, acc.gaps) for f, m, x in acc.rows()]
    rows.sort(key=lambda r: r[1])
    return rows, meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ESP-SDR → طيف 2.4 GHz (CSV)")
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=2_000_000,
                    help="السرعة اللي بدا بيها الـ firmware (2000000؛ 1000000 إلا بنيتيه بـ Plan B)")
    ap.add_argument("--switch-1m", action="store_true", help="من بعد الاتصال: BAUD 1000000")
    ap.add_argument("--gain", type=int, default=None,
                    help="GAIN MANUAL <index> (شوف LIMITS? فـ --info). بلاه = AGC")
    ap.add_argument("--info", action="store_true", help="ghir INFO / LIMITS / SPECINFO")
    ap.add_argument("--rate", type=int, default=40, help="MS/s: 16 / 40 / 80")
    ap.add_argument("--bins", type=int, default=512)
    ap.add_argument("--ms", type=int, default=2000, help="مدة كل لقطة")
    ap.add_argument("--centers", default=",".join(map(str, DEFAULT_CENTERS)))
    ap.add_argument("--out", default="")
    ap.add_argument("--label", default="", help="مثلاً: baseline / nrf_on / nrf_off")
    ap.add_argument("--note", default="", help="الإعداد: channel، PA، الهوائي، المسافة…")
    a = ap.parse_args(argv)

    import serial  # pyserial — ghir هنا، باش الـ tests ما يحتاجوهش
    port = serial.Serial(a.port, a.baud, timeout=3)
    dev = EspSdr(port)
    try:
        dev.sync()
        if a.switch_1m:
            dev.switch_baud(1_000_000)
        if a.info:
            for k, v in dev.info().items():
                print(f"{k}: {v}")
            return 0
        dev.set_gain(a.gain)
        fw = firmware_version(dev)
        info = dev.cmd("INFO")
        centers = [int(c) for c in a.centers.split(",")]
        rows, meta = sweep(dev, centers, a.rate * 1_000_000, a.bins, a.ms)
        meta.update(fw_version=fw, info=info, baud=port.baudrate)
    except (TimeoutError, RuntimeError) as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1
    finally:
        with contextlib.suppress(OSError):
            port.write(b"RELEASE\n")          # نرجعو الـ lease (وإلا كيرجع بوحدو من بعد 5 s)
        port.close()

    meta["time"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    meta["gain"] = "AGC" if a.gain is None else a.gain
    meta["label"], meta["note"] = a.label, a.note
    print("| ch | MHz | mean dB | max dB |\n|---|---|---|---|")
    for ch, m, x in per_channel(rows):
        print(f"| {ch} | {wifi_channel_center(ch)} | {m} | {x} |")
    if any(v["gaps"] for v in meta["centers"].values()):
        print("\nℹ️ snapshots بفجوات (ESP32 عادي): القياس = عينة، ماشي تسجيل متواصل")
    if a.out:
        write_csv(a.out, rows, meta)
        print(f"→ {os.path.abspath(a.out)} ({len(rows)} نقطة)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
