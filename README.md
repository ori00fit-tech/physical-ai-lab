# 🧪 PHYSICAL AI LAB

![ESP32 Build](https://github.com/ori00fit-tech/physical-ai-lab/actions/workflows/esp32-build.yml/badge.svg)

مختبر شخصي متعدد التخصصات: **Electronics → Embedded → Wireless → Linux/Cloud → AI → Security → Robotics**.

> الهدف: نصمم جهاز، نبرمجه، نربطه بالشبكة، نأمّنه، ونحلل بياناته بـ AI ديالنا.

## 📂 هيكل المستودع

| المجلد | المجال | الحالة |
|---|---|---|
| `00-foundations/` | أساسيات الإلكترونيات، Multimeter، اللحام | 🟢 الشهر 1 |
| `01-embedded-esp32/` | ESP32، Sensors، FreeRTOS | 🟢 الشهر 1 |
| `02-wireless-rf/` | CC1101، NRF24، شبكات لاسلكية | ⚪ الشهر 2 |
| `03-linux-cloud/` | Oracle VPS، Docker، MQTT، FastAPI | ⚪ الشهر 3 |
| `04-ai-hybrid/` | Ollama، RAG، Agents | ⚪ الشهر 4 |
| `05-cybersecurity/` | MQTT Security، Wireshark، IDS | ⚪ الشهر 5 |
| `06-robotics/` | Servo، Stepper، Physical AI | ⚪ الشهر 6 |
| `07-networking/` | Routers، DHCP، DNS، VLAN | ⚪ موازي |
| `08-data-science/` | Pandas، Anomaly Detection | ⚪ موازي |
| `09-dashboard/` | Web/PWA للهاتف و Mecool | ⚪ موازي |
| `10-hardware-repair/` | Samsung R510، PCB | ⚪ موازي |
| **`platform/`** | **Control Center:** Lab Node firmware + MQTT/DB/Grafana + API/Dashboard + WireGuard + backups | 🟢 v0.4 |
| `capstones/` | المشاريع الكبرى اللي كتجمع كلشي | ⚪ لاحقاً |
| `shared/` | `pins.h` + `secrets.h.example` مشتركين | 🔧 |
| `tools/` | `serial_logger.py`، `build_all.sh` (+ envs `ci-*`) | 🔧 |
| `docs/` | Templates، Inventory، Safety | 📘 |
| `journal/` | يوميات المختبر | 📓 |

## 🚀 كيفاش نبدا؟

1. اقرأ `SAFETY.md` (مرة وحدة، مهم).
2. `pip install -r tools/requirements.txt` و `cp shared/include/secrets.h.example shared/include/secrets.h`
3. كمّل `INVENTORY.md` (الموديلات الدقيقة ديال ESP32).
4. تبّع `ROADMAP.md` وعلّم ✅ على كل مرحلة كتسالي.
5. كل تجربة = نسخة من `docs/templates/experiment.md`.
6. كتب سطرين فـ `journal/` على كل جلسة.

## 🛠️ الأدوات اللي خاصك

| الأداة | علاش |
|---|---|
| VS Code + PlatformIO | برمجة ESP32 |
| PulseView (sigrok) | Logic Analyzer |
| Git | Commit بعد كل تجربة خدامة |
| Docker | من الشهر 3 |

## 📏 قواعد المستودع

- تجربة ما خدماتش؟ **كتبها حتى هي** فـ `results` — الفشل معلومة.
- Commit message: `esp32: dht11+oled working` / `rf: cc1101 range test 10m`.
- ما تحطش passwords ولا Wi-Fi credentials فالكود → `secrets.h` (موجود فـ `.gitignore`).
- كل push كيـcompili مشاريع ESP32 أوتوماتيكياً (GitHub Actions). ❌ أحمر = صلح قبل ما تكمل.
- Pins جديدة؟ زيدهم فـ `shared/include/pins.h` ماشي فالمشروع.
