# 🧠 platform/ — PHYSICAL AI CONTROL CENTER (v0.4)

العمود الفقري ديال المختبر. كل مشروع فـ `01`→`10` كيتعلم مهارة، ومن بعد كيتزاد هنا كـ module.

## Architecture
```
 ┌──────────── ESP32 Lab Node ────────────┐
 │ DHT11 · PIR · OLED  (offline-first)    │
 │ event queue · WireGuard (اختياري)       │
 └───────────────┬────────────────────────┘
                 │ MQTT  lab/<id>/{telemetry,event,status}
 ┌───────────────▼──────── server (Docker) ─────────────────┐
 │ Mosquitto ──► ingest.py ──► PostgreSQL ──┬──► Grafana     │
 │ (ACL/device)   (Python)      (lab DB)    └──► API + Dash  │
 │                                  ▲            (read-only) │
 │                             backup.sh                     │
 └───────────────────────────────────────────────────────────┘
        ▲ Phase 2: WireGuard 10.13.13.0/24     ▲ SSH tunnel / VPN
   ESP32 ← الدار                         الهاتف / Mac / Mecool
```

## المحتوى
| المجلد | الدور | الحالة |
|---|---|---|
| `firmware/lab-node/` | Firmware واحد لكل ESP32 (+ env ديال WireGuard) | `IMPLEMENTED` (CI) |
| `server/ingest/` | MQTT → PostgreSQL (ما كيطيحش بـ payload خايب) | `IMPLEMENTED` (tests + Docker) |
| `server/api/` | FastAPI read-only + dashboard للهاتف (PWA) + anomalies | `IMPLEMENTED` (tests + Docker) |
| `server/grafana/` | Datasource + dashboard "Lab Overview" (provisioned) | `IMPLEMENTED` (Docker) |
| `server/backup.sh` | `pg_dump` يومي + restore | `IMPLEMENTED` (Docker) |
| `server/vps/setup-oracle.sh` | أول تجهيز ديال VPS | `IMPLEMENTED` (ما تجربش) |
| `server/vps/wireguard.sh` | Phase 2: VPN + peers | `IMPLEMENTED` (ما تجربش على VPS) |

> `IMPLEMENTED` = الكود خدام فـ CI/Docker. باش يولي `TESTED` خاص hardware حقيقي (شوف `docs/STATUS.md`).

## MQTT Topics
| Topic | Payload | مثال |
|---|---|---|
| `lab/<id>/telemetry` | JSON أرقام | `{"temp_c":22.5,"humidity":48,"rssi":-61}` |
| `lab/<id>/event` | JSON + `type` | `{"type":"motion","count":3,"age_ms":0}` |
| `lab/<id>/status` | `online`/`offline` (retained, LWT) | `offline` |

قواعد:
- `<id>` = MQTT username. الـ ACL كيمنع جهاز يكتب فـ topic ديال جهاز آخر.
- `ingest` كيرفض: NaN/Infinity، أرقام كبار بزاف، أسماء فيها حروف غريبة، payload > 4KB، > 32 metric.
- Motion ملي MQTT مقطوع → كيتخزن فـ queue (16) وكيتصيفط من بعد. `age_ms` = شحال تعطل.

## API (port 8000)
| Endpoint | شنو كيرجع |
|---|---|
| `GET /` | Dashboard للهاتف (زيدو لـ Home screen = PWA) |
| `GET /api/health` | `{"status":"ok","db":"ok"}` (بلا token) |
| `GET /api/devices` | الأجهزة + `online` (status + آخر 60s) |
| `GET /api/devices/{id}/latest` | آخر قيمة لكل metric |
| `GET /api/telemetry?device=&metric=&minutes=60` | Time series |
| `GET /api/events?device=&limit=50` | آخر الأحداث |
| `GET /api/anomalies?device=&metric=&minutes=360&z=3` | قيم بعيدة على المتوسط (z-score) |
| `GET /api/docs` | Swagger |

الأمان: `Authorization: Bearer $API_TOKEN` (من `.env`). DB role `api_reader` = SELECT فقط.

```bash
TOKEN=$(grep ^API_TOKEN .env | cut -d= -f2)
curl -H "Authorization: Bearer $TOKEN" localhost:8000/api/devices
```

## Phases
| Phase | فين كيخدم server | الاتصال ديال ESP32 | الحالة |
|---|---|---|---|
| **1 — Home** | Mac أو PS4 | LAN (`MQTT_BIND=<LAN-IP>`) | ⬅️ نبداو هنا |
| **2 — Cloud** | Oracle VPS | WireGuard (`vps/wireguard.sh`) | `IMPLEMENTED` |
| **3 — TLS** | Oracle VPS | MQTT 8883 + certs | ⬜ الشهر 5 |
| **4 — API + AI** | Oracle VPS | API ✅ · AI agent كيقرا API ⬜ | 🟡 |

## Quick start — Phase 1 (فالدار)
```bash
# 1. Server (Mac/PS4)
cd platform/server
./init.sh
sed -i 's/^MQTT_BIND=.*/MQTT_BIND=192.168.1.X/' .env   # IP ديال الجهاز
sed -i 's/^API_BIND=.*/API_BIND=192.168.1.X/' .env     # (اختياري) dashboard من الهاتف فالدار
./add-device.sh esp32-node-1                            # نسخ القيم لـ secrets.h
docker compose up -d --build

# 2. Firmware
cp shared/include/secrets.h.example shared/include/secrets.h   # عمّر Wi-Fi + القيم
cd platform/firmware/lab-node && pio run -e esp32dev -t upload && pio device monitor

# 3. تأكد
docker compose exec db psql -U lab -d lab -c "SELECT * FROM devices;"
# Dashboard: http://192.168.1.X:8000   ·   Grafana: http://127.0.0.1:3000 → Lab Overview
```

## Quick start — Oracle VPS (Phase 2)
```bash
ssh ubuntu@<VPS-IP>
curl -fsSLO https://raw.githubusercontent.com/ori00fit-tech/physical-ai-lab/main/platform/server/vps/setup-oracle.sh
less setup-oracle.sh          # اقراه قبل ما تشغلو
sudo bash setup-oracle.sh

git clone https://github.com/ori00fit-tech/physical-ai-lab && cd physical-ai-lab/platform/server
sudo bash vps/wireguard.sh setup                       # + Oracle Security List: UDP 51820
./init.sh
sed -i 's/^MQTT_BIND=.*/MQTT_BIND=10.13.13.1/' .env
./add-device.sh esp32-node-1
sudo bash vps/wireguard.sh add-peer esp32-node-1 --esp32   # → WG_* لـ secrets.h
sudo bash vps/wireguard.sh add-peer mac                    # → config لـ Mac/هاتف
docker compose up -d --build
```
Firmware مع VPN: `pio run -e esp32dev-wireguard -t upload` (خاص WG_* فـ `secrets.h`).

الوصول من الـ Mac:
| الطريقة | Grafana | Dashboard |
|---|---|---|
| SSH tunnel | `ssh -L 3000:127.0.0.1:3000 ubuntu@<VPS>` | `ssh -L 8000:127.0.0.1:8000 ubuntu@<VPS>` |
| WireGuard (`API_BIND=10.13.13.1`) | tunnel | `http://10.13.13.1:8000` |

## Backups
```bash
./backup.sh                                   # → backups/lab-YYYYmmdd-HHMMSS.sql.gz (كيخلي 14 يوم)
./backup.sh --restore backups/lab-….sql.gz    # ⚠️ كيمسح البيانات الحالية
# Cron:  17 3 * * * cd ~/physical-ai-lab/platform/server && ./backup.sh >> backups/backup.log 2>&1
```
⚠️ Backup فنفس الـ VPS ماشي backup: `scp` لـ Mac/PS4 مرة فالسيمانة.

## Upgrade v0.3 → v0.4 (إلا كان عندك DB قديمة)
`db/init/*` كيخدمو غير على volume جديد. باش تزيد role ديال API لـ DB موجودة:
```bash
./init.sh                         # كيزيد API_DB_PASSWORD و API_TOKEN لـ .env
. ./.env
docker compose exec -T db psql -U lab -d lab -v ON_ERROR_STOP=1 <<SQL
CREATE ROLE api_reader LOGIN PASSWORD '$API_DB_PASSWORD';
GRANT CONNECT ON DATABASE lab TO api_reader;
GRANT USAGE ON SCHEMA public TO api_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO api_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO api_reader;
SQL
docker compose up -d --build
```

## Tests
```bash
pip install -r server/ingest/requirements.txt -r server/api/requirements.txt pytest httpx
python -m pytest -q server/ingest server/api          # بلا DB: unit tests فقط
# مع DB فارغة ديال tests (⚠️ كيمسح الجداول):
TEST_DATABASE_URL=postgresql://lab:pw@localhost:5432/labtest python -m pytest -q server/ingest server/api
```

## أسئلة Grafana أولى
```sql
-- آخر حرارة لكل جهاز
SELECT time, device, value FROM telemetry
WHERE metric = 'temp_c' AND $__timeFilter(time) ORDER BY time;
```
