#!/usr/bin/env python3
"""serial_logger.py — كيسجل CSV اللي كيخرج من ESP32 فـ data/raw/.

Usage:
    python tools/serial_logger.py --list
    python tools/serial_logger.py --port /dev/ttyUSB0 --name dht11
    python tools/serial_logger.py --port /dev/cu.usbserial-0001 --name dht11 --minutes 60

القواعد:
    - السطر الأول اللي فيه فاصلة وما فيهش أرقام = header.
    - السطور اللي كتبدا بـ ERR أو ما فيهاش نفس عدد الأعمدة كيتسجلو فـ .log ماشي فـ CSV.
    - كل سطر كيتزاد ليه عمود host_time (ISO) باش نعرفو الوقت الحقيقي.
"""
import argparse
import datetime as dt
import sys
import time
from pathlib import Path

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("pyserial ناقص: pip install -r tools/requirements.txt")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "raw"


def is_header(line: str) -> bool:
    parts = line.split(",")
    return len(parts) > 1 and not any(_is_number(p) for p in parts)


def _is_number(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="ESP32 serial → CSV")
    ap.add_argument("--port", help="مثلاً /dev/ttyUSB0 أو COM3")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--name", default="session", help="سمية الـ dataset")
    ap.add_argument("--minutes", type=float, default=0, help="0 = حتى Ctrl+C")
    ap.add_argument("--list", action="store_true", help="عرض الـ ports")
    args = ap.parse_args()

    if args.list:
        for p in list_ports.comports():
            print(f"{p.device}\t{p.description}")
        return 0
    if not args.port:
        ap.error("--port مطلوب (استعمل --list باش تشوف الـ ports)")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    csv_path = DATA_DIR / f"{stamp}_{args.name}.csv"
    log_path = DATA_DIR / f"{stamp}_{args.name}.log"

    deadline = time.time() + args.minutes * 60 if args.minutes else None
    header_cols = None
    rows = skipped = 0

    print(f"→ {csv_path.relative_to(ROOT)}  (Ctrl+C باش توقف)")
    with serial.Serial(args.port, args.baud, timeout=1) as ser, \
         open(csv_path, "w", encoding="utf-8") as csv_f, \
         open(log_path, "w", encoding="utf-8") as log_f:
        try:
            while deadline is None or time.time() < deadline:
                raw = ser.readline()
                if not raw:
                    continue
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                now = dt.datetime.now().isoformat(timespec="seconds")

                if header_cols is None and is_header(line):
                    header_cols = len(line.split(","))
                    csv_f.write(f"host_time,{line}\n")
                    print(f"header: {line}")
                elif header_cols and len(line.split(",")) == header_cols \
                        and not line.startswith("ERR"):
                    csv_f.write(f"{now},{line}\n")
                    csv_f.flush()
                    rows += 1
                    print(f"[{rows}] {line}")
                else:
                    log_f.write(f"{now} {line}\n")
                    skipped += 1
        except KeyboardInterrupt:
            pass

    print(f"\n✅ {rows} rows · {skipped} other lines → {log_path.name}")
    if header_cols is None:
        print("⚠️ ما لقيتش header. دير reset للـ ESP32 بعد ما يبدا الـ logger.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
