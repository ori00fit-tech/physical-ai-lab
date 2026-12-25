# 🧠 platform/ — PHYSICAL AI CONTROL CENTER (v0.5)

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال L9 (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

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
| `server/grafana/` | Datasource + dashboards "Lab Overview" و "Wireless Observatory" (provisioned) | `IMPLEMENTED` (Docker) |
| profile `alerts` | ntfy + [🤖 lab-report](../04-ai-hybrid/02-lab-report/) كل 10 د → تنبيه للهاتف | `IMPLEMENTED` (Docker) |
| `server/backup.sh` | `pg_dump` يومي + restore | `IMPLEMENTED` (Docker) |
| `server/vps/setup-oracle.sh` | أول تجهيز ديال VPS | `IMPLEMENTED` (ما تجربش) |
| `server/vps/wireguard.sh` | Phase 2: VPN + peers | `IMPLEMENTED` (ما تجربش على VPS) |
| `server/mqtt_check.sh` | اختبار الأمان ديال MQTT (anonymous، password، ACL) | `IMPLEMENTED` (Docker) |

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
| `GET /api/stats` | حجم DB + عدد الصفوف + أقدم بيانات (مراقبة retention) |
| `GET /api/docs` | Swagger |

الأمان:
| القاعدة | التفاصيل |
|---|---|
| Token إجباري | `Authorization: Bearer $API_TOKEN` لكل `/api/*` (غير `health`) |
| Fail closed | `API_TOKEN` خاوي ولا < 16 حرف → **503**، ماشي "بلا مصادقة". و compose ما كيبداش بلاه |
| DB | role `api_reader` = SELECT فقط |
| Dashboard | Token فـ `sessionStorage` (كيتمسح ملي تسد الـ tab). كيتحفظ فـ الجهاز ghir إلا وافقتي. زر ⎋ = خروج |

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

## Retention (حجم DB)
ESP32 كيصيفط قراءة كل 10s → ~50k سطر فالنهار لكل جهاز. بلا retention، DB كتكبر بلا حد.

| البيانات | كتبقى | من بعد |
|---|---|---|
| `telemetry` (خام) | `RETENTION_DAYS` (90) | كتتلخص فـ `telemetry_hourly` (avg/min/max/n) ثم كتتمسح |
| `telemetry_hourly` | ديما | صغير بزاف: سطر/ساعة/metric |
| `events` | `EVENT_RETENTION_DAYS` (365) | كتتمسح |

- `ingest` كيدير هادشي كل ساعة فـ thread (`PRUNE_EVERY_S`). التلخيص والمسح = statement واحد → ما كيضيع حتى قياس.
- بدّل فـ `.env`: `RETENTION_DAYS=30` · `0` = ما تمسح والو.
- راقب: `curl -H "Authorization: Bearer $TOKEN" localhost:8000/api/stats`

## Backups
```bash
./backup.sh                                   # → backups/lab-….sql.gz + verify أوتوماتيكي (كيخلي 14 يوم)
./backup.sh --verify [backups/lab-….sql.gz]   # restore فـ DB مؤقتة (lab_verify) + عدد الصفوف
./backup.sh --restore backups/lab-….sql.gz    # ⚠️ كيمسح البيانات الحالية
# Cron:  17 3 * * * cd ~/physical-ai-lab/platform/server && ./backup.sh >> backups/backup.log 2>&1
```
| الحماية | كيفاش |
|---|---|
| Backup خاوي | كيترفض |
| Backup ما كيترجعش | verify كيفشل → الملف كيولي `.BROKEN`، والقدام **ما كيتمسحوش** |
| القرص عامر | ≥ `DISK_WARN_PCT` (80%) → ⚠️ فـ `backup.log` |

⚠️ Backup فنفس الـ VPS ماشي backup: `scp` لـ Mac/PS4 مرة فالسيمانة.

## 🔐 MQTT check (الأمان)
```bash
./mqtt_check.sh <device-id> <password>     # password = اللي عطاك add-device.sh
```
| الاختبار | المتوقع |
|---|---|
| الجهاز كيكتب فـ `lab/<id>/…` | ✅ |
| anonymous · password غالط | ❌ مرفوض |
| الكتابة فـ `lab/<جهاز-آخر>/…` · القراءة | ❌ تلوحات (ACL) |

تجرب فـ Docker (v0.7.1): 5/5 ✅. كيستعمل topic `lab/<id>/diag` (ingest كيتجاهلو).

## 🔁 من بعد انقطاع (reboot ديال الـ VPS، الضو طفا)
| الخطوة | أوتوماتيكي؟ | تحقق |
|---|---|---|
| Docker كيشعل | ✅ `systemctl enable docker` (`setup-oracle.sh`) | `systemctl is-active docker` |
| الخدمات كيرجعو | ✅ `restart: unless-stopped` (حتى profile `alerts`) | `docker compose --profile alerts ps` → كلهم `running` |
| WireGuard | ✅ `wg-quick@wg0` enabled (`wireguard.sh`) | `sudo wg show` |
| lab-report | ✅ إلا الـ API مازال ما واجدش → كيعاود من بعد 60 s | `docker compose logs --tail 5 lab-report` |
| التنبيهات | ✅ ما كتتعاودش (state فـ volume `report-data`) | — |
| الأجهزة | ✅ كيعاودو يتصلو بوحدهم (retry كل 5 s) | Grafana → Device health |

**تجرب فـ Docker (v0.7.1):** restart ديال Docker daemon → 7/7 خدمات رجعو بلا `compose up`.
⚠️ **صلحنا:** `add-device.sh` كان كيدير `docker compose kill -s SIGHUP` → Docker كيعلم mosquitto "manually stopped" → **ما كانش كيرجع من بعد reboot**. دابا: `docker compose exec mosquitto kill -HUP 1`.
إلا زدتي أجهزة بنسخة قديمة ديال `add-device.sh`: دير مرة وحدة `docker compose restart mosquitto`.

### Restore drill (جربو مرة فـ الشهر)
```bash
./backup.sh                                          # backup + verify
./backup.sh --restore backups/lab-….sql.gz           # كيطلب "yes"
docker compose exec db psql -U lab -d lab -c "select count(*) from telemetry"
```
تجرب فـ Docker (v0.7.1): 7253 صف → مسح → restore → 7253 · API ✅ · Grafana ✅ · ingest كيكتب ✅.
Dashboards ديال Grafana = ملفات فـ Git (`grafana/dashboards/`) → ما محتاجينش backup ديالهم. اللي تبدل من الواجهة وما تصيفطش لـ Git كيضيع.

### ntfy بلا إنترنت
ntfy self-hosted → الهاتف كيوصلو مباشرة عبر LAN ولا WireGuard، بلا إنترنت. ⚠️ iPhone: الإشعارات فـ الخلفية كتحتاج غالباً relay ديال ntfy.sh (شوف docs ديال ntfy على iOS). Android: كيخدم مباشرة.

## Upgrade v0.4 → v0.5 (DB موجودة)
```bash
git pull
docker compose exec -T db psql -U lab -d lab -v ON_ERROR_STOP=1 < db/init/04-retention.sql
docker compose up -d --build
```
بلا هاد الخطوة: `ingest` كيبقى خدام ولكن كيكتب فـ log بلي `telemetry_hourly` ناقص، و `/api/stats` كيرجع خطأ.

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

## ✅ Phase 2: test ديال القبول (على VPS حقيقي)
CI كيـcompili ghir. هاد الـ checklist هو اللي كيخلي Phase 2 `TESTED`:

| # | Test | الأمر | النتيجة المنتظرة |
|---|---|---|---|
| 1 | `wg0` طالع | `sudo wg show wg0` | `listening port: 51820` |
| 2 | ESP32 متصل | `sudo wg show wg0 latest-handshakes` | handshake < 2 دقايق · OLED: `V:ok` |
| 3 | MQTT عبر VPN | `docker compose logs ingest \| tail` | ما كاينش `ignored`، الصفوف كيتزادو |
| 4 | 1883 ما كيبانش برا | من الهاتف بـ 4G: `nc -vz <VPS-IP> 1883` | **timeout / refused** |
| 5 | انقطاع الإنترنت | طفي الـ router 2 دقايق وشعلو | ESP32 كيرجع بوحدو (`MQTT connected`) |
| 6 | Reboot ديال VPS | `sudo reboot` | `wg0` + 5 containers طالعين بلا تدخل |
| 7 | 24 ساعة | Grafana → Lab Overview | الخط بلا gaps كبار |

> كتب النتائج فـ `docs/templates/experiment.md` → Phase 2 = `TESTED`.

## Tests
```bash
pip install -r server/ingest/requirements.txt -r server/api/requirements.txt pytest httpx
python -m pytest -q server/ingest server/api          # بلا DB: unit tests فقط
# مع DB فارغة ديال tests (⚠️ كيمسح الجداول) — خاص كل db/init/*.sql:
for f in server/db/init/*.sql; do psql "$TEST_DATABASE_URL" -f "$f"; done
TEST_DATABASE_URL=postgresql://lab:pw@localhost:5432/labtest python -m pytest -q server/ingest server/api
```

## أسئلة Grafana أولى
```sql
-- آخر حرارة لكل جهاز
SELECT time, device, value FROM telemetry
WHERE metric = 'temp_c' AND $__timeFilter(time) ORDER BY time;
```
