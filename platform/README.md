# 🧠 platform/ — PHYSICAL AI CONTROL CENTER

العمود الفقري ديال المختبر. كل مشروع فـ `01`→`10` كيتعلم مهارة، ومن بعد كيتزاد هنا كـ module.

## Architecture
```
 ┌──────────── ESP32 Lab Node ────────────┐
 │ DHT11 · PIR · OLED  (offline-first)    │
 └───────────────┬────────────────────────┘
                 │ MQTT  lab/<id>/{telemetry,event,status}
 ┌───────────────▼──── server (Docker) ───────────────┐
 │ Mosquitto ──► ingest.py ──► PostgreSQL ──► Grafana │
 │ (ACL/device)   (Python)      (lab DB)    (read-only)│
 └────────────────────────────────────────────────────┘
        ▲ Phase 2: WireGuard          ▲ SSH tunnel
   ESP32 ← الدار                  الهاتف / Mac / Mecool
```

## المحتوى
| المجلد | الدور | الحالة |
|---|---|---|
| `firmware/lab-node/` | Firmware واحد لكل ESP32 | `IMPLEMENTED` (CI) |
| `server/` | Mosquitto + Postgres + ingest + Grafana | `IMPLEMENTED` (tested بلا Docker) |
| `server/vps/setup-oracle.sh` | أول تجهيز ديال VPS | `IMPLEMENTED` (ما تجربش) |

## MQTT Topics
| Topic | Payload | مثال |
|---|---|---|
| `lab/<id>/telemetry` | JSON أرقام | `{"temp_c":22.5,"humidity":48,"rssi":-61}` |
| `lab/<id>/event` | JSON + `type` | `{"type":"motion","count":3}` |
| `lab/<id>/status` | `online`/`offline` (retained, LWT) | `offline` |

قاعدة: `<id>` = MQTT username. الـ ACL كيمنع جهاز يكتب فـ topic ديال جهاز آخر.

## Phases
| Phase | فين كيخدم server | الاتصال ديال ESP32 | الحالة |
|---|---|---|---|
| **1 — Home** | Mac أو PS4 | LAN (`MQTT_BIND=<LAN-IP>`) | ⬅️ نبداو هنا |
| **2 — Cloud** | Oracle VPS | WireGuard (PS4 gateway أو ESP32 مباشرة) | ⬜ |
| **3 — TLS** | Oracle VPS | MQTT 8883 + certs | ⬜ الشهر 5 |
| **4 — API + AI** | Oracle VPS | FastAPI + AI agent كيقرا DB | ⬜ |

## Quick start — Phase 1 (فالدار)
```bash
# 1. Server (Mac/PS4)
cd platform/server
./init.sh
sed -i 's/^MQTT_BIND=.*/MQTT_BIND=192.168.1.X/' .env   # IP ديال الجهاز
./add-device.sh esp32-node-1                            # نسخ القيم لـ secrets.h
docker compose up -d --build

# 2. Firmware
cp shared/include/secrets.h.example shared/include/secrets.h   # عمّر Wi-Fi + القيم
cd platform/firmware/lab-node && pio run -t upload && pio device monitor

# 3. تأكد
docker compose exec db psql -U lab -d lab -c "SELECT * FROM devices;"
```

## Quick start — Oracle VPS
```bash
ssh ubuntu@<VPS-IP>
curl -fsSLO https://raw.githubusercontent.com/ori00fit-tech/physical-ai-lab/main/platform/server/vps/setup-oracle.sh
less setup-oracle.sh          # اقراه قبل ما تشغلو
sudo bash setup-oracle.sh
```
Grafana من الـ Mac: `ssh -L 3000:127.0.0.1:3000 ubuntu@<VPS-IP>` ← http://localhost:3000

## أسئلة Grafana أولى
```sql
-- آخر حرارة لكل جهاز
SELECT time, device, value FROM telemetry
WHERE metric = 'temp_c' AND $__timeFilter(time) ORDER BY time;
```
