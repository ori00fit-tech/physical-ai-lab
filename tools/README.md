# tools/

| الأداة | الدور |
|---|---|
| `serial_logger.py` | ESP32 Serial → `data/raw/*.csv` |
| `build_all.sh` | يـcompili كل مشاريع ESP32 (نفس اللي كيدير CI) |

## Setup
```bash
pip install -r tools/requirements.txt
```

## serial_logger
```bash
python tools/serial_logger.py --list                       # شوف الـ ports
python tools/serial_logger.py --port /dev/ttyUSB0 --name dht11 --minutes 60
```

| المدخل | المخرج |
|---|---|
| `millis,temp_c,humidity` | `host_time,millis,temp_c,humidity` |
| `12000,22.5,48.0` | `2026-12-10T05:40:12,12000,22.5,48.0` |
| `ERR: DHT read failed` | كيمشي لـ `.log` |

> ⚠️ سد `pio device monitor` قبل — port واحد ما يتحلش جوج مرات.

## build_all
```bash
./tools/build_all.sh
```
