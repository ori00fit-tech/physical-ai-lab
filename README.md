# 🧪 PHYSICAL AI LAB

![ESP32 Build](https://github.com/ori00fit-tech/physical-ai-lab/actions/workflows/esp32-build.yml/badge.svg)

> **من LED كيشعل → لجهاز ذكي كيصيفط البيانات ديالو للهاتف ديالك، وAI كيفهمها.**
> خطوة بخطوة. كل level صغير، كيخدم، وكيبني على اللي قبلو.

```
 Level 1                 Level 5               Level 9                    من بعد
 💡 LED كيشعل   ──►   🌡️ حساس + شاشة   ──►   📱 البيانات فالهاتف   ──►   🤖 AI · 📡 RF · 🦾 Robots
```

---

## 🎮 التقدم ديالك

علّم `[x]` ملي تسالي level، ودير commit. هادي هي الخريطة ديالك.

- [ ] **L0** 🛠️ Setup
- [ ] **L1** 💡 First Light
- [ ] **L2** 📏 Multimeter
- [ ] **L3** 🌗 PWM
- [ ] **L4** 🚨 Interrupts
- [ ] **L5** 🌡️ Sensor + Screen
- [ ] **L6** 🔥 Soldering
- [ ] **L7** 🦇 Ultrasound
- [ ] **L8** 📈 First Data
- [ ] **L9** 📱 Lab Online → 🏅 **Lab Engineer**

| Level | شنو كتعلم | الوقت | خاصك |
|---|---|---|---|
| L0 | الأدوات، compile بلا board | 30 د | PC |
| L1 | Upload، GPIO، Serial | 20 د | ESP32 + كابل USB |
| L2 | V، I، R، Ohm's law | 1 س | Multimeter، مقاومات، LED |
| L3 | PWM، duty، gamma | 45 د | — |
| L4 | Interrupts، non-blocking | 45 د | PIR، Buzzer |
| L5 | I2C، أول CSV | 1 س | DHT11، OLED |
| L6 | اللحام | 1–2 س | Soldering station |
| L7 | Timing (µs)، voltage divider | 1 س | HC-SR04، 1kΩ + 2kΩ |
| L8 | Pandas، outliers، رسوم | 30 د | CSV ديال L5 |
| L9 | MQTT، Docker، DB، Dashboard | 2 س | Mac/PS4 + Docker |

> ⏱️ المجموع: ~10 ساعات. جلسة وحدة فالنهار = **جوج سيمانات**.

---

## 🗺️ الـ Levels

كل level فيه نفس الشكل:

| الرمز | المعنى |
|---|---|
| 🎯 | شنو غادي تعلم |
| ▶️ | فين تبدا |
| ✅ | سالا ملي… (الدليل) |
| 🏆 | تحدي البوس (اختياري، ولكن ممتع) |
| 🎮 | **Quest**: الشرح الممتع خطوة بخطوة (أمثلة محسوبة، تجارب، أسئلة، شارة 🏅) |

### L0 🛠️ Setup — "الورشة واجدة"
- 🎯 تنصب الأدوات وتـcompili أول مشروع **بلا ما تربط حتى حاجة**.
- ▶️ الخطوات:
  ```bash
  # VS Code + extension "PlatformIO IDE"، و Python 3
  git clone https://github.com/ori00fit-tech/physical-ai-lab && cd physical-ai-lab
  pip install -r tools/requirements.txt
  cp shared/include/secrets.h.example shared/include/secrets.h
  pio run -d 01-embedded-esp32/01-blink
  ```
- 📖 اقرا [`SAFETY.md`](SAFETY.md) (5 دقايق، مرة وحدة).
- 🎮 **Quest:** [`00-foundations/00-setup/LEARN.md`](00-foundations/00-setup/LEARN.md)
- ✅ كتشوف `[SUCCESS]`.
- 🏆 عمّر [`INVENTORY.md`](INVENTORY.md): الموديل الدقيق ديال ESP32 (مكتوب على الـ chip).

### L1 💡 First Light — "أول حياة"
- 🎯 ترفع كود لـ ESP32 وتشوف الـ LED كيشعل.
- ▶️ [`01-embedded-esp32/01-blink`](01-embedded-esp32/01-blink/)
- 🎮 **Quest:** [`01-embedded-esp32/01-blink/LEARN.md`](01-embedded-esp32/01-blink/LEARN.md)
- ✅ الـ LED كيرمش + `LED ON` / `LED OFF` فـ monitor.
- 🏆 **SOS** بالـ Morse (`··· −−− ···`).

### L2 📏 Multimeter — "نشوفو الكهرباء"
- 🎯 تقيس V و R و I، وتتأكد من `V = I × R` بأرقام ديالك.
- ▶️ [`00-foundations/electronics/01-multimeter`](00-foundations/electronics/01-multimeter/)
- 🎮 **Quest:** [`00-foundations/electronics/01-multimeter/LEARN.md`](00-foundations/electronics/01-multimeter/LEARN.md)
- ✅ الجدول ديال 5 تجارب عامر.
- 🏆 قيس GPIO2 ملي LED ديال L1 شاعل: شحال بالضبط؟ (3.3V؟)

### L3 🌗 PWM — "نص ضو"
- 🎯 تفهم كيفاش ESP32 كيدير "نص جهد" بـ ON/OFF سريع.
- ▶️ [`01-embedded-esp32/04-pwm-fade`](01-embedded-esp32/04-pwm-fade/) — بلا wiring
- 🎮 **Quest:** [`01-embedded-esp32/04-pwm-fade/LEARN.md`](01-embedded-esp32/04-pwm-fade/LEARN.md)
- ✅ كتبدل بين 3 modes بـ `m` وكتعرف علاش mode 2 أحلى.
- 🏆 قيس duty `25` بالـ Multimeter. واش = 3.3 × 0.25؟

### L4 🚨 Interrupts — "الإنذار"
- 🎯 ESP32 كيتنبه ghir ملي كاين حركة (interrupt)، بلا ما يبقى يسول.
- ▶️ [`01-embedded-esp32/03-pir-alarm`](01-embedded-esp32/03-pir-alarm/)
- 🎮 **Quest:** [`01-embedded-esp32/03-pir-alarm/LEARN.md`](01-embedded-esp32/03-pir-alarm/LEARN.md)
- ✅ دوز يدك → Buzzer كيصفر + `MOTION #n`.
- 🏆 زر **ARM / DISARM**.

### L5 🌡️ Sensor + Screen — "الجهاز كيهضر"
- 🎯 I2C، حساس حقيقي، شاشة، وأول **dataset** ديالك.
- ▶️ [`01-embedded-esp32/02-dht11-oled`](01-embedded-esp32/02-dht11-oled/)
- 🎮 **Quest:** [`01-embedded-esp32/02-dht11-oled/LEARN.md`](01-embedded-esp32/02-dht11-oled/LEARN.md)
- ✅ الحرارة فـ OLED + CSV ديال 60 دقيقة فـ `data/raw/`.
- 🏆 Logic Analyzer: شوف address `0x3C` فـ PulseView.

### L6 🔥 Soldering — "يديك ولاو أدوات"
- 🎯 لحمة نقية، ولحام headers على module.
- ▶️ [`00-foundations/electronics/02-soldering`](00-foundations/electronics/02-soldering/)
- 🎮 **Quest:** [`00-foundations/electronics/02-soldering/LEARN.md`](00-foundations/electronics/02-soldering/LEARN.md)
- ✅ 10 نقاط لامعين + continuity ✅ فكلهم.
- 🏆 صاوب **voltage divider** (1kΩ + 2kΩ) على perfboard، غادي تحتاجو فـ L7.

### L7 🦇 Ultrasound — "نقيسو بالصوت"
- 🎯 تقيس الوقت بالـ microseconds، وتحمي GPIO من 5V.
- ▶️ [`01-embedded-esp32/05-hcsr04-distance`](01-embedded-esp32/05-hcsr04-distance/)
- 🎮 **Quest:** [`01-embedded-esp32/05-hcsr04-distance/LEARN.md`](01-embedded-esp32/05-hcsr04-distance/LEARN.md)
- ✅ 4 قياسات (10 / 30 / 50 / 100 cm) مع الخطأ %.
- 🏆 **Parking sensor:** Buzzer كيصفر أسرع كل ما قربتي.

### L8 📈 First Data — "الأرقام كيولو أجوبة"
- 🎯 ملخص، gaps، outliers، ورسم، من CSV ديال L5.
- ▶️ [`08-data-science/01-first-dataset`](08-data-science/01-first-dataset/) — جرب `--demo` الأول
- 🎮 **Quest:** [`08-data-science/01-first-dataset/LEARN.md`](08-data-science/01-first-dataset/LEARN.md)
- ✅ PNG ديال الحرارة ديالك + عدد الـ outliers.
- 🏆 نفخ على DHT11 وسط التسجيل. واش السكريبت شدّك؟

### L9 📱 Lab Online — "المختبر فالجيب"
- 🎯 ESP32 → MQTT → Database → **Dashboard فالهاتف** + Grafana.
- ▶️ [`platform/`](platform/) → "Quick start — Phase 1"
- 🎮 **Quest:** [`platform/LEARN.md`](platform/LEARN.md)
- ✅ كتشوف الحرارة ديال الدار فالهاتف (`http://<PC-IP>:8000`).
- 🏆 Grafana → "Lab Overview": شحال من حركة فالساعة دازت فالدار؟

🎉 **ساليتي L9؟** عندك دابا مختبر IoT حقيقي، وهادا هو الأساس ديال كلشي من بعد.

---

## 🌳 من بعد: اختار الطريق ديالك

ما كاينش ترتيب. تبّع الفضول ديالك.

| الطريق | أول مهمة | فين |
|---|---|---|
| ☁️ **Cloud** | المختبر على Oracle VPS عبر WireGuard | [`platform/`](platform/) → Phase 2 |
| 📡 **Wireless** ⭐ | 🎮 Wireless Observatory: NRF24 → CC1101 433 MHz → Wi-Fi، كلشي فـ Grafana | [`02-wireless-rf/`](02-wireless-rf/) |
| 🤖 **AI** | 🤖 Lab Report: كيشرح شنو وقع + تنبيه للهاتف (+ Ollama) | [`02-lab-report/`](04-ai-hybrid/02-lab-report/) |
| 🔐 **Security** | Wireshark على MQTT: شنو كيبان بلا TLS؟ | [`05-cybersecurity/`](05-cybersecurity/) |
| 🦾 **Robotics** | Servo pan-tilt كيتبع الحركة | [`06-robotics/`](06-robotics/) |
| 🌐 **Networking** | VLAN للمختبر بعيد على شبكة الدار | [`07-networking/`](07-networking/) |
| 🔧 **Repair** | Power supply ديال المختبر من الخردة | [`10-hardware-repair/salvage/`](10-hardware-repair/salvage/) |
| 🏁 **Capstone** | كلشي مجموع: Physical AI Control Center | [`capstones/`](capstones/) |

الخطة الكاملة ديال 6 أشهر: [`ROADMAP.md`](ROADMAP.md).

---

## 📓 العادات اللي كتخليك تتقدم

| العادة | كيفاش | علاش |
|---|---|---|
| Journal | سطرين فـ `journal/YYYY-MM-DD.md` كل جلسة | تعرف فين وقفتي |
| Experiment | نسخة من [`docs/templates/experiment.md`](docs/templates/experiment.md) | أرقام ماشي إحساس |
| الفشل | كتبو فـ "المشاكل والحلول" | الفشل معلومة |
| Commit | `esp32: hcsr04 TESTED 2% error @50cm` | التاريخ ديالك |
| Status | `IMPLEMENTED` → `TESTED` → `VERIFIED` ([STATUS](docs/STATUS.md)) | دليل لكل مستوى |

---

## 📏 قواعد قصيرة

- 🔑 Passwords و Wi-Fi ghir فـ `shared/include/secrets.h` (ما كيطلعش لـ Git).
- 📌 Pins جداد ghir فـ [`shared/include/pins.h`](shared/include/pins.h).
- ⚡ GPIO = **3.3V max**. 5V؟ → voltage divider (L7).
- ✅ كل push كيـcompili كلشي + tests. ❌ أحمر = صلح قبل ما تكمل.
- 📡 RF و Security: ghir الأجهزة والشبكات ديالك ([`SAFETY.md`](SAFETY.md)).
- 🔐 لقيتي ثغرة؟ [`SECURITY.md`](SECURITY.md) (تبليغ خاص، ماشي issue).

---

## 🆘 ملي تحصل

| المشكل | جرب |
|---|---|
| Port ما بانش | كابل data (ماشي ghir charge) · driver CP2102 / CH340 |
| `Connecting.....` بلا نهاية | ضغط **BOOT** ملي يبدا upload |
| `secrets.h` missing | `cp shared/include/secrets.h.example shared/include/secrets.h` |
| OLED ما بانش | بدّل `OLED_I2C_ADDR` لـ `0x3D` فـ `pins.h` |
| DHT `nan` | 10kΩ pull-up · ما تقراش أسرع من كل 2s |
| CI أحمر | `bash tools/build_all.sh` محلياً وشوف الـ log |

---

## 📂 هيكل المستودع

| المجلد | شنو فيه |
|---|---|
| `00-foundations/` | الإلكترونيات: Multimeter، اللحام |
| `01-embedded-esp32/` | مشاريع ESP32 (L1–L7) |
| `02-wireless-rf/` … `07-networking/` | الطرق من بعد L9 |
| `08-data-science/` | تحليل البيانات (L8) |
| `09-dashboard/` | Web / PWA |
| `10-hardware-repair/` | إصلاح + أدوات من الخردة |
| **`platform/`** | **Control Center:** firmware + MQTT + DB + API + Grafana + VPN (L9) |
| `capstones/` | المشاريع الكبرى |
| `shared/` | `pins.h` + `secrets.h.example` |
| `tools/` | `serial_logger.py`، `build_all.sh` |
| `docs/` | Templates، Status levels |
| `journal/` | اليوميات |

| الأداة | علاش | من |
|---|---|---|
| VS Code + PlatformIO | ESP32 | L0 |
| Python 3 | Logger + تحليل | L0 |
| PulseView (sigrok) | Logic Analyzer | L5 |
| Docker | المنصة | L9 |

---

## 📜 License
| شنو | الرخصة | الملف |
|---|---|---|
| الكود: firmware، Python، scripts، Docker، dashboards | **MIT** | [`LICENSE`](LICENSE) |
| الدروس والوثائق: كل ملفات Markdown (`*.md`) والصور | **CC BY-SA 4.0** | [`docs/LICENSE`](docs/LICENSE) |

CC BY-SA = تقدر تنقل وتبدل الدروس، بشرط تذكر المصدر وتشاركها بنفس الرخصة.
