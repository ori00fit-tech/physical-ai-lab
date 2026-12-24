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
| 3 | CC1101 433 MHz: link + RSSI/noise floor بين modules ديالنا | `cc_rssi_dbm`، `cc_loss_pct` فـ Grafana | ⬜ |
| 4 | Wi-Fi: RSSI ديال الـ router ديالنا + ازدحام الـ channels (أرقام مجمعة، بلا MAC/SSID ديال الناس) | `wifi_rssi_dbm`، `wifi_ap_count` | ⬜ |
| 5 | AI Data Assistant + تنبيهات الهاتف (V0.5 #10) | ملخص + تنبيه على loss عالي | ⬜ من بعد #1 |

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
- [ ] CC1101: Link Sub-GHz (فترددات مسموحة)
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
