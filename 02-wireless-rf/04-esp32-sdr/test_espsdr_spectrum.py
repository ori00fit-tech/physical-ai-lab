"""Tests ديال espsdr_spectrum.py — بـ جهاز مزور كيهضر نفس الـ protocol (بلا hardware)."""
import json
import struct
import zlib

import pytest

import espsdr_spectrum as es

RATE = 40_000_000
BINS = 64


def make_frame(codes: bytes, seq=0, ffts=4, flags=0b1000, mult=2, bad_crc=False) -> bytes:
    n = len(codes)
    head = struct.pack("<4sIQIHBBHBB", b"SPC1", seq, 0, 0, ffts, flags, 0, 0, n.bit_length() - 1, mult)
    body = head + codes
    crc = zlib.crc32(body) & 0xFFFFFFFF
    return body + struct.pack("<I", crc ^ (1 if bad_crc else 0))


def tone_codes(center, tone_mhz, n=BINS, floor=40, peak=160):
    freqs = es.bin_freqs_mhz(center, RATE, n)
    k = min(range(n), key=lambda i: abs(freqs[i] - tone_mhz))
    return bytes(peak if i == k else floor for i in range(n))


class FakeEspSdr:
    """كيجاوب على SYNC / INFO / SPECINFO? / FREQ / SPEC بحال الـ firmware (حسب docs/spectrum.md)."""

    def __init__(self, tone_mhz=2437.0, bad_every=0):
        self.out = bytearray()
        self.inbuf = b""
        self.freq = 2442
        self.tone = tone_mhz
        self.bad_every = bad_every
        self.cmds = []
        self.baudrate = 2_000_000

    def write(self, data: bytes):
        self.inbuf += data
        while b"\n" in self.inbuf:
            line, self.inbuf = self.inbuf.split(b"\n", 1)
            self.handle(line.decode())

    def handle(self, line):
        self.cmds.append(line)
        if line.startswith("SYNC"):
            self.out += b"boot noise\x00\xff\n" + line.encode() + b"\n"
        elif line == "INFO":
            self.out += b"ESP32SDR 6 burst 16380\n"
        elif line == "SPECINFO?":
            prof = {"continuous": False, "transports": ["UART"],
                    "profiles": [[RATE, 1, BINS, 1, 1], [80_000_000, 0, 512, 1, 1]]}
            self.out += b"SPECINFO " + json.dumps(prof).encode() + b"\n"
        elif line.startswith("FREQ"):
            self.freq = int(line.split()[1])
            self.out += b"OK\n"
        elif line.startswith("SPEC "):
            self.out += f"SPEC {BINS} {RATE} 1 {self.freq}\n".encode()
            for s in range(5):
                bad = self.bad_every and s % self.bad_every == 0
                self.out += make_frame(tone_codes(self.freq, self.tone), seq=s, bad_crc=bad)
            self.out += b"SPECEND 0 0 1 1 100 0 0 5 0 0 20 0\n"
        elif line == "VERSION?":
            self.out += b'VERSION {"git":"3ab3b65","built":"2026-11-16"}\n'
        elif line.startswith("GAIN"):
            self.out += b"OK\n"
        elif line.startswith("BAUD "):
            self.out += f"OK {line}\n".encode()
        elif line == "RELEASE":
            self.out += b"OK\n"
        else:
            self.out += b"ERR unknown\n"

    def read(self, n):
        chunk, self.out[:] = bytes(self.out[:n]), self.out[n:]
        return chunk

    def readline(self):
        i = self.out.find(b"\n")
        if i < 0:
            return self.read(len(self.out))
        return self.read(i + 1)


# ---------------------------------------------------------------- frames
def test_parse_frame_ok_and_crc():
    f = es.parse_frame(make_frame(bytes(range(64)), seq=7))
    assert (f.seq, f.ffts, f.gaps, len(f.codes)) == (7, 4, True, 64)
    with pytest.raises(ValueError, match="CRC"):
        es.parse_frame(make_frame(bytes(64), bad_crc=True))
    with pytest.raises(ValueError, match="magic"):
        es.parse_frame(b"XXXX" + make_frame(bytes(64))[4:])


def test_bin_frequencies_natural_order():
    f = es.bin_freqs_mhz(2442, RATE, 8)              # 5 MHz/bin
    assert f == [2442, 2447, 2452, 2457, 2422, 2427, 2432, 2437]


def test_accumulator_mean_is_linear_not_db():
    acc = es.Accumulator([2442.0])
    acc.add(es.Frame(0, 1, 0, 2, bytes([0])))       # 0 dB  → 1
    acc.add(es.Frame(1, 1, 0, 2, bytes([20])))      # 10 dB → 10
    [(_, mean, mx)] = acc.rows(trim=0)
    assert round(mean, 2) == round(10 * __import__("math").log10(5.5), 2) and mx == 10


# ---------------------------------------------------------------- device
def test_sync_skips_boot_noise_and_info():
    dev = es.EspSdr(FakeEspSdr())
    dev.sync()
    assert dev.info()["info"].startswith("ESP32SDR")


def test_unknown_profile_explains_options():
    dev = es.EspSdr(FakeEspSdr())
    with pytest.raises(RuntimeError, match="كاين"):
        dev.pick_profile(16_000_000, 256)


def test_sweep_finds_tone_on_right_channel():
    fake = FakeEspSdr(tone_mhz=2437.0)              # channel 6
    rows, meta = es.sweep(es.EspSdr(fake), (2422, 2442, 2462), RATE, BINS, 500)
    peak_f = max(rows, key=lambda r: r[3])[1]
    assert abs(peak_f - 2437) <= 1                   # الـ peak فـ التردد الصحيح
    chans = {c: x for c, _, x in es.per_channel(rows)}
    assert chans[6] > chans[1] and chans[6] > chans[11]   # channels كيتداخلو (±10 MHz)، البعاد لا
    assert all(v["frames"] == 5 and v["gaps"] for v in meta["centers"].values())
    assert "SPEC 500 1 1 0 1 64" in fake.cmds


def test_bad_crc_frames_are_dropped_not_fatal():
    fake = FakeEspSdr(bad_every=2)                   # frames 0, 2, 4 خايبين
    acc = es.EspSdr(fake).spectrum(2442, [RATE, 1, BINS, 1, 1], 500)
    assert acc.frames == 2


def test_no_raw_iq_in_csv(tmp_path):
    rows, meta = es.sweep(es.EspSdr(FakeEspSdr()), (2442,), RATE, BINS, 500)
    meta.update(gain=20, label="nrf_on", fw_version="3ab3b65")
    p = tmp_path / "s.csv"
    es.write_csv(str(p), rows, meta)
    import csv as _csv
    recs = list(_csv.DictReader(p.read_text().splitlines()[1:]))
    assert list(recs[0]) == es.CSV_COLUMNS
    r = recs[0]
    assert (r["label"], r["gain"], r["fw_version"], r["center_mhz"]) == ("nrf_on", "20", "3ab3b65", "2442")
    assert int(r["samples"]) == int(r["ffts"]) * BINS == 20 * BINS
    assert r["timestamp"][:2] == "20" and r["gaps"] == "1"
    assert not any("iq" in c.lower() for c in es.CSV_COLUMNS)   # قدرة ghir، بلا I/Q


def test_switch_baud_and_gain():
    fake = FakeEspSdr()
    dev = es.EspSdr(fake)
    dev.switch_baud(1_000_000)
    dev.set_gain(20)
    dev.set_gain(None)
    assert fake.baudrate == 1_000_000
    assert fake.cmds[0] == "BAUD 1000000" and fake.cmds[1].startswith("SYNC")
    assert fake.cmds[-2:] == ["GAIN MANUAL 20", "GAIN HARDWARE"]


def test_firmware_version_from_json_and_fallback():
    assert es.firmware_version(es.EspSdr(FakeEspSdr())) == "3ab3b65"

    class Old(FakeEspSdr):
        def handle(self, line):
            if line == "VERSION?":
                self.out += b"ERR unknown\n"
            else:
                super().handle(line)
    assert es.firmware_version(es.EspSdr(Old())) == "unknown"
