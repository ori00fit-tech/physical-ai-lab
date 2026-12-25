# 🗺️ Roadmap — 6 أشهر

> 🎮 جديد هنا؟ بدا بالـ **Levels L0 → L9** فـ [README](README.md). هاد الملف = الخطة الكاملة.

## 🎯 V0.2 — Hardware Verified Foundation (دابا)
| # | المهمة | شكون | الحالة |
|---|---|---|---|
| 1 | كمّل `INVENTORY.md` (موديل ESP32، تردد CC1101، OLED address) | أنت | 🟡 CC1101 = 433 MHz ✅ · باقي 🔍 على القطع |
| 2 | أكّد `shared/include/pins.h` مع الـ board الحقيقي | أنت | ⬜ |
| 3 | Blink على board حقيقي → `TESTED` | أنت | ⬜ |
| 4 | DHT11 + OLED → `TESTED` + أول CSV | أنت | ⬜ |
| 5 | Logic Analyzer: I2C decode ديال OLED | أنت | ⬜ |
| 6 | MQTT: passwd init + port مقيد | ✅ PR v0.2 | ✅ |
| 7 | Oracle VPS: SSH keys + iptables (ماشي UFW) + Docker → `setup-oracle.sh` | أنت | ⬜ |
| 8 | أول ESP32 → MQTT (عبر WireGuard) | مشترك | ⬜ |
| 9 | أول experiment موثق `VERIFIED` | أنت | ⬜ |

## 🎯 V0.3 — Platform (Control Center)
| # | المهمة | الحالة |
|---|---|---|
| 1 | Lab Node firmware (DHT11+PIR+OLED → MQTT) | `IMPLEMENTED` |
| 2 | Server stack (Mosquitto+Postgres+ingest+Grafana) | `IMPLEMENTED` |
| 3 | Phase 1: server على Mac/PS4 + Lab Node حقيقي | ⬜ |
| 4 | Oracle VPS: `setup-oracle.sh` | ⬜ |
| 5 | Phase 2: ESP32 → VPS عبر WireGuard | ⬜ |
| 6 | أول dashboard فـ Grafana | `IMPLEMENTED` (provisioned: Lab Overview) |

## 🎯 V0.4 — Hardening + API + VPN
| # | المهمة | الحالة |
|---|---|---|
| 1 | `ingest` ما كيطيحش بـ payload خايب (NaN، أرقام كبار، `\u0000`) | `IMPLEMENTED` (tests + Docker) |
| 2 | Firmware: queue ديال motion events + `millis()` overflow | `IMPLEMENTED` (CI) |
| 3 | API read-only (FastAPI) + dashboard للهاتف (PWA) | `IMPLEMENTED` (tests + Docker) |
| 4 | Anomaly detection (z-score) فـ API | `IMPLEMENTED` |
| 5 | `backup.sh` + restore | `IMPLEMENTED` (Docker) |
| 6 | WireGuard: `vps/wireguard.sh` + firmware env | `IMPLEMENTED` (CI) — ⬜ على VPS حقيقي |
| 7 | CI: Postgres tests + shellcheck + compose + Docker build | `IMPLEMENTED` |
| 8 | Stack القديم `03-linux-cloud/mqtt-stack` → `platform/server` | ✅ |

> ⬜ اللي باقي كيحتاج **hardware حقيقي** (أنت): V0.2 #1–5، #7–9 و V0.3 #3–5.

## 🎯 V0.5 — من "كيتـcompila" لـ "خدام فالواقع"
قاعدة: ما نزيدوش مشاريع كبار جداد قبل ما المنصة تخدم Hardware → Cloud.

| # | المهمة | معيار القبول | الحالة |
|---|---|---|---|
| 1 | ESP32 حقيقي (Blink → Lab Node) | `TESTED` + سطر فـ journal | ⬜ أنت |
| 2 | MQTT محلي (Phase 1) | بيانات حقيقية فـ `telemetry` | ⬜ أنت |
| 3 | Oracle + WireGuard | الـ 7 tests ديال `platform/README.md` → "Phase 2: test ديال القبول" | ⬜ أنت |
| 4 | API token: fail closed | token خاوي/قصير = 503 (tests) | `IMPLEMENTED` |
| 5 | Retention + أرشيف ساعي + `/api/stats` | tests + Docker: 0 قياس ضاع | `IMPLEMENTED` |
| 6 | Backup verify + تنبيه القرص | backup مخسور كيترفض (Docker) | `IMPLEMENTED` |
| 7 | Dashboard: token فـ session | Cancel ما كيعلقش، خروج ⎋ | `IMPLEMENTED` |
| 8 | السلامة: HEPA فـ الشفاط، جهد المروحة | README محدثين | ✅ |
| 9 | جرد الخردة + `INVENTORY.md` (❓) | كلشي محدد | 🟡 المشتريات معمرة · باقي 🔍 على القطع |
| 10 | AI Data Assistant (كيقرا `/api/*`) | أول ملخص ذكي لبيانات حقيقية | ⬜ من بعد #1–3 |

> مستويات الحالة: [docs/STATUS.md](docs/STATUS.md)

## 🎯 V0.6 — Wireless Observatory = أول E2E حقيقي
قاعدة: كل قياس لاسلكي كيدوز فـ نفس المنصة (MQTT → Postgres → Grafana). ما كاين حتى infra جديدة، وما كنشريو والو.

| # | المهمة | معيار القبول | الحالة |
|---|---|---|---|
| 1 | NRF24 link quality (ping ↔ pong) | تجارب 1–6 فـ [README](02-wireless-rf/01-nrf24-link/) + panels ديال Grafana عامرين | `IMPLEMENTED` (CI) · ⬜ أنت |
| 2 | Logic Analyzer: SPI decode ديال NRF24 | screenshot ديال PulseView فـ experiment | ⬜ أنت |
| 3 | CC1101 433 MHz: link + RSSI/noise floor بين modules ديالنا | `cc_rssi_dbm`، `cc_loss_pct` فـ Grafana | `IMPLEMENTED` → [02-cc1101-observatory](02-wireless-rf/02-cc1101-observatory/) · ⬜ أنت |
| 4 | Wi-Fi: RSSI ديال الـ router ديالنا + ازدحام الـ channels (أرقام مجمعة، بلا MAC/SSID ديال الناس) | `wifi_rssi_dbm`، `wifi_ap_count` | `IMPLEMENTED` → [03-wifi-observatory](02-wireless-rf/03-wifi-observatory/) · ⬜ أنت |
| 5 | AI Data Assistant + تنبيهات الهاتف (V0.5 #10) | ملخص + تنبيه على loss عالي | `IMPLEMENTED` → [02-lab-report](04-ai-hybrid/02-lab-report/) (Docker: تنبيه وصل لـ ntfy) |
| 6 | Grafana: dashboard "Wireless Observatory" | الـ 3 راديوهات فـ صفحة وحدة | `IMPLEMENTED` (Docker، بيانات مصنوعة) |

> كلشي فـ V0.6 مكتوب ومجرب فـ CI/Docker. الباقي **عندك أنت**: flash → قياسات حقيقية → journal → `TESTED`.

## 🎯 V0.7 — Wireless Intelligence (من بعد ما V0.6 يولي TESTED)
البنية: [`docs/wireless-architecture.md`](docs/wireless-architecture.md). نفس القاعدة: 0 DH، نفس المنصة.

| # | المهمة | معيار القبول | الحالة |
|---|---|---|---|
| 1 | أسبوع ديال بيانات حقيقية من الـ 3 observatories | 7 أيام فـ Grafana + 3 أحداث مكتوبين فـ journal | ⬜ أنت |
| 2 | تقييم Lab Report: واش الشرح صاب؟ | جدول: الحدث الحقيقي ↔ شنو قال المساعد (≥ 5 حالات) | ⬜ من بعد #1 |
| 3 | Range test NRF24 vs CC1101 (1/5/10/20 m + حيوط) | CSV + graph فـ experiment | ⬜ |
| 4 | ESP32 Wi-Fi CSI → `csi_motion` (فكرة) · الطيف ولا V0.7.2 | [04-esp32-sdr](02-wireless-rf/04-esp32-sdr/) | `PLANNED` |
| 5 | Anomaly detection أحسن من z-score (seasonality يومية، Isolation Forest على CSV) | يلقى نفس الأحداث بـ false alarms أقل | ⬜ من بعد #1 |
| 6 | RAG على الـ docs + journal (Ollama) | يجاوب "علاش طاح NRF24 نهار X؟" من journal | ⬜ |
| 7 | MQTT TLS + test ديال WireGuard على Oracle | `mosquitto_sub` بلا TLS = مرفوض · peer من الهاتف خدام | ⬜ |
| 8 | Board inventory: كل ESP32 → id، الدور، الـ pins | جدول فـ `INVENTORY.md` | ⬜ أنت |

> 🔧 **قبل أي حاجة جديدة:** [`docs/HARDWARE-VALIDATION.md`](docs/HARDWARE-VALIDATION.md) (8 اختبارات على الأجهزة الحقيقية).

## 🧰 V0.7.1 — Lab Readiness (ماشي features جداد: نخليو المختبر قابل للاستعمال والنتائج موثوقة)
| # | المهمة | النتيجة | الحالة |
|---|---|---|---|
| 1 | Hardware Safety + GPIO | [`HARDWARE-SAFETY.md`](docs/HARDWARE-SAFETY.md) · **CC1101 CSN: 5 → 15** (كان مشترك مع NRF24) | `IMPLEMENTED` |
| 2 | Device health | `uptime_s` · `free_heap` · `min_free_heap` · `rssi` · `wifi_disconnects` · `mqtt_connects` · `boot_reason` · `fw_version` + watchdog (5 s) · panel فـ Grafana | `IMPLEMENTED` (CI + Grafana) |
| 3 | Data quality + calibration | [`DATA-QUALITY.md`](docs/DATA-QUALITY.md) · [`CALIBRATION.md`](docs/CALIBRATION.md) · `sim-*` = synthetic | `IMPLEMENTED` |
| 4 | Device registry | [`config/devices.yaml`](config/devices.yaml) + `tools/registry_check.py` (CI) | `IMPLEMENTED` |
| 5 | MQTT security test | `platform/server/mqtt_check.sh` | Docker ✅ 5/5 |
| 6 | Backup / restore / reboot | restore drill + reboot drill · **صلحنا:** mosquitto ما كانش كيرجع من بعد reboot | Docker ✅ |
| 7 | Hardware Validation 1–8 | `tools/hw_check.py --journal` → `journal/hardware-tests/` | ⬜ **أنت** |

## 🔬 V0.7.2 — ESP32 Wi-Fi Spectrum Experiment (تجربة مستقلة، 0 DH)
ESP-SDR (ESPARGOS، GPL) على ESP32 عندنا → طيف 2.4 GHz → CSV. **ما كتمسش** الـ firmware ولا المنصة.
| المهمة | الحالة |
|---|---|
| تحقق من الـ repo + الترخيص + الحدود | ✅ [`04-esp32-sdr`](02-wireless-rf/04-esp32-sdr/) |
| Host tool (MIT، من الـ protocol) + tests | `IMPLEMENTED` |
| Flash + baseline + NRF24 ON/OFF + مقارنة مع Wi-Fi Observatory | ⬜ **أنت** (من بعد Hardware Validation ديال V0.7.1، ولا board فارغة) |
| MQTT / Grafana | 🚫 ماشي قبل ما الالتقاط يتبت |

## 🧠 V0.8 — Wireless Intelligence Engine (`PLANNED`، ما كنبداوهاش قبل Hardware Validation)
ما كاين حتى جهاز جديد. نفس البيانات (NRF24 + CC1101 + Wi-Fi) → محرك تحليل واحد كيقارن البيئة اللاسلكية عبر الزمن.

| # | الميزة | شنو كتعطينا | كتبني على |
|---|---|---|---|
| 1 | Signal Anomaly Detection | أحداث بـ false alarms أقل (baseline حسب الساعة ديال النهار) | `/api/anomalies` + Lab Report |
| 2 | RF Environment Mapping | خريطة RSSI ديال الدار (كل بيت = نقطة) | Quest Wi-Fi M4 + CC1101 |
| 3 | Historical Signal Analysis | "هاد السيمانة vs اللي فاتت" | `telemetry_hourly` |
| 4 | Automatic Experiment Comparison | جوج تجارب (مثلاً هوائي A vs B) → جدول الفرق | experiments + CSV |
| 5 | AI-generated Lab Reports | تقرير أسبوعي + Ollama | `02-lab-report` |
| 6 | Device Health Monitoring | uptime، reconnects، RSSI ديال كل ESP32 | `devices` + `rssi` |

---

> المدة مقترحة. ما تدوزش للمرحلة الجاية حتى تكون النتيجة ديال هادي خدامة.

## الشهر 1 — Electronics & Embedded
- [ ] Ohm's law: V = I × R (تجربة حقيقية بالـ Multimeter)
- [ ] قياس Voltage / Current / Resistance / Continuity → `00-foundations/electronics/01-multimeter`
- [ ] أول لحام: Soldering practice → `00-foundations/electronics/02-soldering`
- [ ] ESP32 Blink → `01-embedded-esp32/01-blink`
- [ ] PWM (LED fade) → `01-embedded-esp32/04-pwm-fade`
- [ ] DHT11 + OLED → `01-embedded-esp32/02-dht11-oled`
- [ ] PIR alarm → `01-embedded-esp32/03-pir-alarm`
- [ ] HC-SR04 + voltage divider → `01-embedded-esp32/05-hcsr04-distance`
- [ ] أول تحليل CSV → `08-data-science/01-first-dataset`
- [ ] Logic Analyzer: نشوف I2C ديال OLED فـ PulseView
- **🎯 النتيجة:** أول جهاز ذكي خدام

## الشهر 2 — Wireless & Networking
- [ ] SPI / UART / I2C (فهم + Logic Analyzer)
- [ ] NRF24: Link بين جوج ESP32 → `02-wireless-rf/01-nrf24-link` (`IMPLEMENTED`)
- [ ] CC1101: Link Sub-GHz (فترددات مسموحة) → `02-wireless-rf/02-cc1101-observatory` (`IMPLEMENTED`)
- [ ] Wi-Fi: ازدحام الـ channels → `02-wireless-rf/03-wifi-observatory` (`IMPLEMENTED`)
- [ ] Packet loss + latency test (مدمج فـ `01-nrf24-link` → Grafana)
- [ ] TCP/IP basics + MQTT
- **🎯 النتيجة:** شبكة لاسلكية تجريبية

## الشهر 3 — Linux & Cloud
- [ ] Oracle VPS: SSH keys، firewall (iptables ديال Oracle، ماشي UFW)، updates → `platform/server/vps/setup-oracle.sh`
- [ ] Docker + Docker Compose
- [ ] Mosquitto (MQTT) → `platform/server` (ACL لكل جهاز)
- [x] PostgreSQL + FastAPI → `platform/server/{db,api}`
- [ ] ESP32 → MQTT → DB
- **🎯 النتيجة:** منصة IoT متصلة

## الشهر 4 — AI & ML
- [ ] Ollama (نقيس واش PS4 يقدر)
- [ ] Pandas على بيانات الحساسات
- [x] Anomaly detection بسيط → `GET /api/anomalies` (z-score)
- [ ] RAG على توثيق المختبر
- **🎯 النتيجة:** Hybrid AI

## الشهر 5 — Cybersecurity
- [ ] MQTT: auth + TLS
- [ ] Wireshark على شبكة المختبر
- [ ] Device authentication
- [ ] Log analysis + alerts
- **🎯 النتيجة:** مختبر IoT آمن

## الشهر 6 — Robotics & Integration
- [ ] Servo pan-tilt
- [ ] Stepper + ULN2003
- [x] Dashboard (هاتف + Mecool) → `http://<server>:8000` (PWA) — ⬜ kiosk على Mecool
- [ ] Capstone 01: Physical AI Control Center
- **🎯 النتيجة:** مختبر متكامل
