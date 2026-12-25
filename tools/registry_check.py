#!/usr/bin/env python3
"""registry_check.py — كيتحقق من config/devices.yaml قبل ما توصل حتى خيط.

    python tools/registry_check.py                 # ✅ ولا لائحة ديال المشاكل
    python tools/registry_check.py --table         # + جدول الأجهزة (Markdown)

كيقلب على:
  - id ماشي صالح لـ MQTT (نفس القاعدة ديال add-device.sh)، "ingest"، "sim-*"، ids معاودين
  - GPIO معاود فـ نفس الـ device (مثلاً جوج CSN على نفس الـ pin)
  - GPIO 6–11 (flash) · 12 (strapping خطير) · output على 34–39 (input ghir)
  - pin مختالف على shared/include/pins.h
  - status / board ماشي معروفين
Exit code 1 إلا كان شي خطأ. محتاج PyYAML (pip install pyyaml).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ID_RE = re.compile(r"^[a-z0-9-]{3,32}$")          # = add-device.sh
STATUSES = {"PLANNED", "IMPLEMENTED", "TESTED", "VERIFIED"}
FLASH_PINS = set(range(6, 12))
INPUT_ONLY = set(range(34, 40))
# الأدوار اللي كيقراو ghir (مسموح ليهم 34–39)
INPUT_ROLES = ("ECHO", "PIR", "GDO0", "GDO2", "MISO", "ADC", "LDR")


def parse_pins_h(path: Path) -> dict[str, int]:
    """#define PIN_X 5 / #define PIN_Y PIN_X → {"X": 5, "Y": 5}"""
    raw = dict(re.findall(r"^#define\s+PIN_(\w+)\s+(\S+)", path.read_text(), re.M))
    out: dict[str, int] = {}
    for name, val in raw.items():
        seen = set()
        while val.startswith("PIN_") and val not in seen:
            seen.add(val)
            val = raw.get(val[4:], val)
        if val.isdigit():
            out[name] = int(val)
    return out


def check(reg: dict, pins_h: dict[str, int]) -> list[str]:
    errs: list[str] = []
    boards = reg.get("boards") or {}
    seen: set[str] = set()
    for i, d in enumerate(reg.get("devices") or []):
        did = str(d.get("id", f"<device {i}>"))
        where = f"`{did}`"
        if not ID_RE.match(did):
            errs.append(f"{where}: id ماشي صالح (a-z، 0-9، '-'، 3–32)")
        if did == "ingest":
            errs.append(f"{where}: 'ingest' محجوز للخدمة (عندو read على lab/#)")
        if did.startswith("sim-"):
            errs.append(f"{where}: 'sim-*' = synthetic، ما كيتسجلش هنا (docs/DATA-QUALITY.md)")
        if did in seen:
            errs.append(f"{where}: id معاود")
        seen.add(did)
        if d.get("status") not in STATUSES:
            errs.append(f"{where}: status '{d.get('status')}' ماشي من {sorted(STATUSES)}")
        if d.get("board") not in boards:
            errs.append(f"{where}: board '{d.get('board')}' ماشي فـ boards")

        used: dict[int, str] = {}
        for role, pin in (d.get("pins") or {}).items():
            if not isinstance(pin, int):
                errs.append(f"{where}: {role} = '{pin}' ماشي رقم")
                continue
            if pin in used:
                errs.append(f"{where}: GPIO {pin} مستعمل جوج مرات ({used[pin]} و {role})")
            used[pin] = role
            if pin in FLASH_PINS:
                errs.append(f"{where}: {role} على GPIO {pin} = flash ديال ESP32 (ممنوع)")
            if pin == 12:
                errs.append(f"{where}: {role} على GPIO 12 = strapping (HIGH فـ boot = flash voltage غالط)")
            if pin in INPUT_ONLY and not any(k in role for k in INPUT_ROLES):
                errs.append(f"{where}: {role} على GPIO {pin} = input ghir (34–39)")
            if role in pins_h and pins_h[role] != pin:
                errs.append(f"{where}: {role} = {pin} ولكن pins.h كيقول {pins_h[role]}")
    return errs


def table(reg: dict) -> str:
    rows = ["| id | board | modules | pins | MQTT | fw | status |", "|---|---|---|---|---|---|---|"]
    for d in reg.get("devices") or []:
        pins = " ".join(f"{k}={v}" for k, v in (d.get("pins") or {}).items()) or "—"
        rows.append(f"| `{d['id']}` | {d.get('board')} | {', '.join(d.get('modules') or []) or '—'} "
                    f"| {pins} | {'✅' if d.get('mqtt') else '—'} | {d.get('fw_version', '—')} "
                    f"| {d.get('status')} |")
    return "\n".join(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="تحقق من config/devices.yaml")
    ap.add_argument("--registry", type=Path, default=ROOT / "config" / "devices.yaml")
    ap.add_argument("--pins", type=Path, default=ROOT / "shared" / "include" / "pins.h")
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args(argv)

    reg = yaml.safe_load(a.registry.read_text(encoding="utf-8")) or {}
    errs = check(reg, parse_pins_h(a.pins))
    if a.table:
        print(table(reg) + "\n")
    if errs:
        print(f"❌ {len(errs)} مشكل فـ {a.registry.name}:")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"✅ {len(reg.get('devices') or [])} أجهزة · {len(reg.get('boards') or {})} boards · بلا تعارض")
    return 0


if __name__ == "__main__":
    sys.exit(main())
