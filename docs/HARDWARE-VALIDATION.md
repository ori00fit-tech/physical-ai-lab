# 🔧 Hardware Validation — V0.7

> V0.7 = **IMPLEMENTED** (CI + Docker). ما كتولي مكتملة عملياً حتى تدوز هاد الاختبارات على الأجهزة الحقيقية.
> كل سطر ✅ = سطر فـ `journal/` + أرقام (CSV / screenshot). القواعد: [`STATUS.md`](STATUS.md).

## 0️⃣ قبل الاختبار الأول
1. اقرا [`HARDWARE-SAFETY.md`](HARDWARE-SAFETY.md) ودير الـ checklist ديال "قبل ما تشعل".
2. عمّر `🔍` فـ [`config/devices.yaml`](../config/devices.yaml) (الموديل ديال كل ESP32) ودير `python tools/registry_check.py`.
3. `./mqtt_check.sh <id> <password>` على المنصة (5/5 ✅).
4. ⚠️ CC1101 CSN ولا **GPIO 15** (ماشي 5) من v0.7.1.

## ⚡ الطريقة السريعة: `tools/hw_check.py`
```bash
export API_TOKEN=$(grep ^API_TOKEN platform/server/.env | cut -d= -f2)
python tools/hw_check.py 1 --journal                          # من بعد ما تـflashi الـ 3
python tools/hw_check.py 2 --minutes 10 --journal             # NRF24 على 1 m
python tools/hw_check.py 3 --minutes 30 --journal             # من بعد الـ micro-ondes
python tools/hw_check.py 4 --label "1 m" --journal            # CC1101 قريب
python tools/hw_check.py 4 --label "ورا الحيط" --journal       # CC1101 ورا حيط
python tools/hw_check.py 6 8 --journal                        # Wi-Fi + السيرفر (على Oracle)
```
الأداة كتحكم بنفس المعايير اللي فـ الجدول لتحت، وكتكتب النتيجة فـ `journal/hardware-tests/<اليوم>.md`. اختبارات 5 و 7 (Serial و PulseView) كيبقاو يدويين: زيد الـ screenshot.

## ✅ الـ Checklist
| # | الجهاز | الاختبار | معيار النجاح | الدليل | الحالة |
|---|---|---|---|---|---|
| 1 | ESP32 × 3 | Flash + MQTT (`./add-device.sh` لكل واحد) | `status = online` فـ `/api/devices` للـ 3 | screenshot ديال dashboard | ⬜ |
| 2 | NRF24 (ping ↔ pong) | Packet loss على 1 m لمدة 10 د | loss < 5%، RTT ثابت | CSV + panel ديال Grafana | ⬜ |
| 3 | NRF24 + micro-ondes | شعلها 2 د قريبة | loss كيطلع وكيرجع + Lab Report كيقول "تشويش 2.4 GHz" | report.md + تنبيه ntfy | ⬜ |
| 4 | CC1101 (beacon → observer) | RSSI و SNR على 1 m ثم ورا حيط | SNR > 20 dB على 1 m · RSSI كيهبط ورا الحيط | CSV ديال Serial | ⬜ |
| 5 | CC1101 band scan (`s`) | Scan بـ beacon شاعل وطافي | pic واضح فـ 433.92 ghir ملي شاعل | screenshot ديال Serial | ⬜ |
| 6 | Wi-Fi Observatory | قارن مع الـ router (صفحة الإدارة ديالو) | نفس الـ channel · RSSI ±5 dB مع الهاتف | جدول مقارنة | ⬜ |
| 7 | Logic Analyzer | SPI ديال NRF24 ولا CC1101 فـ PulseView | decode ديال SCK/MOSI/MISO/CSN، كتبان commands | screenshot | ⬜ |
| 8 | Oracle VPS (ARM64) | الـ stack + `--profile alerts` لمدة 7 أيام | ما طاحش · RAM < 1 GB · disk كيتبع retention | `docker stats` + `/api/stats` كل نهار | ⬜ |

## 📏 القياسات المرجعية (Docker، x86، بلا hardware)
باش تقارن مع Oracle:

| الخدمة | RAM (idle) | CPU (idle) |
|---|---|---|
| grafana | ~85 MB | ~2% |
| api | ~40 MB | < 1% |
| db (Postgres) | ~38 MB | < 1% |
| ingest | ~25 MB | < 1% |
| ntfy | ~10 MB | ~0% |
| mosquitto | ~4 MB | ~0% |
| lab-report | ~2 MB (idle) · ~25 MB peak · 0.3 s لكل run | ~0% |
| **المجموع** | **~205 MB** | |

كل الـ images عندهم نسخة `arm64` (تحققت بـ `docker manifest inspect`). Oracle Ampere A1 (حتى 24 GB RAM فـ Free Tier) كافي بزاف.

```bash
# على Oracle، مرة فـ النهار:
docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}'
curl -s -H "Authorization: Bearer $API_TOKEN" http://127.0.0.1:8000/api/stats
```

## 🏁 ملي يكمل كلشي
- بدّل الحالة فـ README ديال كل مشروع لـ ✅ TESTED.
- ROADMAP → V0.6/V0.7: `TESTED`.
- من بعد ghir: V0.8.
