# tools/

| الأداة | الدور |
|---|---|
| `serial_logger.py` | ESP32 Serial → `data/raw/*.csv` |
| `build_all.sh` | يـcompili كل مشاريع ESP32 (نفس اللي كيدير CI) |
| `registry_check.py` | كيتحقق من `config/devices.yaml`: ids، تعارض GPIO (CSN!)، pins ممنوعين، تطابق مع `pins.h` |
| `hw_check.py` | كيحكم على اختبارات [Hardware Validation](../docs/HARDWARE-VALIDATION.md) من البيانات الحقيقية + كيكتب فـ `journal/` |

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

## hw_check
```bash
export API_TOKEN=$(grep ^API_TOKEN platform/server/.env | cut -d= -f2)
python tools/hw_check.py 1                          # ESP32 × 3 online؟
python tools/hw_check.py 4 --label "1 m"            # CC1101 SNR ≥ 20 dB؟
python tools/hw_check.py all --journal              # كلشي → journal/hardware-tests/<اليوم>.md
```
| النتيجة | المعنى |
|---|---|
| ✅ PASS | المعيار تحقق من البيانات |
| ❌ FAIL | ما تحققش، وكيعطيك 💡 شنو تشوف |
| 📝 MANUAL | الأرقام كاينين، ولكن خاصك تقارن بعينيك (router، PulseView) |
| ⏳ NO DATA | ما كاينش بيانات كافية فـ `--minutes` |

Python standard library ghir (بلا `pip install`).

## registry_check
```bash
pip install pyyaml
python tools/registry_check.py --table     # ✅ ولا لائحة المشاكل (مثلاً "GPIO 5 مستعمل جوج مرات")
```
