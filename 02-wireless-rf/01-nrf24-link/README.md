# 01 — NRF24 link quality (ping ↔ pong)

> **الحالة:** 🟡 IMPLEMENTED: **تـcompila ghir** (CI)، ما تجربش على hardware حقيقي. يولي ✅ TESTED ghir ملي يدوز على جوج ESP32 حقيقيين ويتكتب فـ `journal/`.

> 🎮 **جديد على الراديو؟** بدا بـ [**LEARN.md**](LEARN.md): Quest فيه 6 مهام، أمثلة محسوبة، تجارب "توقع ← قيس"، وشارات 🥉🥈🥇.

## 🎯 الهدف
جوج ESP32 كيهضرو بـ NRF24L01+ (2.4 GHz). واحد كيصيفط و واحد كيرجع، ونقيسو جودة الاتصال بالأرقام:

| Metric | المعنى | مزيان |
|---|---|---|
| `nrf_loss_pct` | % ديال الـ packets اللي ما رجعوش | < 1% |
| `nrf_noack_pct` | % ما وصلوش حتى لـ pong (بلا ACK) | < 1% |
| `nrf_rtt_ms` / `nrf_rtt_max_ms` | وقت الذهاب والرجوع (متوسط / أقصى) | ~1–3 ms |
| `nrf_retries` | متوسط عدد المحاولات (0–15) | قريب من 0 |
| `nrf_channel`, `nrf_pa` | الإعدادات اللي تقاس بيها | — |

كل 100 packet (~10 ثواني): ping كيطبع سطر CSV فـ Serial **وكيصيفط** نفس الأرقام لـ `lab/<NRF_DEVICE_ID>/telemetry`.
يعني هاد المشروع هو بيدو **أول تشغيل E2E**: ESP32 → MQTT → Postgres → Grafana (panels: *NRF24 packet loss* و *NRF24 round-trip time*).

## 🧰 المعدات (كلها عندنا: `INVENTORY.md`)
- 2 × ESP32 (ELEGOO CP2102)
- 2 × NRF24L01+PA+LNA + الهوائيات
- Buck converter مضبوط على **3.3V** (Hailege #2) + capacitor 10–100µF لكل module
- Logic Analyzer 24 MHz (اختياري، للـ SPI)

## 🔌 Wiring (نفس الشي فـ جوج الأجهزة)

| NRF24 | ESP32 | ملاحظة |
|---|---|---|
| GND | GND | GND مشترك مع الـ buck |
| VCC | **3.3V من الـ buck** | ❌ ماشي 5V. PA+LNA كيجبد حتى ~115mA، والـ 3V3 ديال اللوحة كيطيح |
| CE | GPIO 33 | `PIN_NRF_CE` |
| CSN | GPIO 5 | `PIN_NRF_CSN` |
| SCK | GPIO 18 | |
| MOSI | GPIO 23 | |
| MISO | GPIO 19 | |
| IRQ | — | ما مستعملش |

- Capacitor **10–100µF** ملصوق مباشرة على VCC/GND ديال الـ module (+ للـ VCC).
- قبل ما تربط: قيس خرج الـ buck بالـ multimeter = **3.3V** (ماشي فوق 3.6V).
- ركب الهوائي **قبل** ما تشعل. PA بلا هوائي يقدر يتحرق.

## ▶️ التشغيل

```bash
cd 02-wireless-rf/01-nrf24-link
pio run -e pong -t upload      # ESP32 #B: ما محتاجش Wi-Fi
pio run -e ping -t upload      # ESP32 #A: محتاج secrets.h
pio device monitor             # على ping
```

**باش ping يبان كـ جهاز منفصل فـ المنصة** (ما يطيحش lab-node):
```bash
cd platform/server && ./add-device.sh nrf-ping
```
وزيد فـ `shared/include/secrets.h`:
```c
#define NRF_DEVICE_ID      "nrf-ping"
#define NRF_MQTT_PASSWORD  "<اللي عطاك add-device.sh>"
```

### أوامر Serial (دخلهم فـ **جوج** الأجهزة باش يبقاو متطابقين)
| أمر | شنو كيدير |
|---|---|
| `p0`..`p3` | PA = MIN / LOW / HIGH / MAX |
| `c0`..`c83` | Channel = 2400+c MHz (default 76 = 2476 MHz) |
| `r` | reset الإحصائيات (ping) |

## ✅ تجارب القبول (كل وحدة سطر فـ journal)

| # | التجربة | المتوقع |
|---|---|---|
| 1 | جوج على المكتب، 1m، `p0` | loss < 1%، RTT ~1–3 ms |
| 2 | نفس الشي بـ `p3` | الـ loss **كيطلع** (تشبع الـ LNA). هادي علاش MIN هو الـ default |
| 3 | قطع الضو على pong | loss = 100% خلال 10s، ورجوع عادي من بعد |
| 4 | حيد الـ capacitor (تجربة قصيرة) | loss/retries كيطلعو. رجعو! |
| 5 | Channel 2 (فوق Wi-Fi ch 1) مقابل 76 | قارن الـ retries. Wi-Fi كيشوش |
| 6 | Grafana | الـ panels جوج كيتعمرو، والجهاز `nrf-ping` online |

النتائج الحقيقية → `journal/` + بدّل الحالة لفوق لـ ✅ TESTED.

## 🔍 Logic Analyzer (SPI)
الكود كيخدم SPI بـ **4 MHz** (`NRF_SPI_HZ` فـ `platformio.ini`) باش الـ analyzer ديال 24 MHz يقدر يقراه.

| Channel | الإشارة |
|---|---|
| D0 | SCK (GPIO 18) |
| D1 | MOSI (GPIO 23) |
| D2 | MISO (GPIO 19) |
| D3 | CSN (GPIO 5) |
| D4 | CE (GPIO 33) |
| GND | GND |

PulseView (sigrok): sample rate **24 MHz**، decoder **SPI** (CPOL 0 / CPHA 0، CS active-low)، ومن فوقو decoder **nRF24L01(+)**.
غادي تشوف `W_TX_PAYLOAD` ديال 8 bytes (seq + sentUs) وقراية الـ `STATUS`.

## 🛟 مشاكل معروفة
| العرض | السبب |
|---|---|
| `ERR: NRF24 ما جاوبش` | wiring SPI، ولا VCC ماشي 3.3V، ولا CE/CSN مقلوبين |
| loss كبير حتى قريب | PA عالي (رجع لـ `p0`)، ولا مكانش capacitor، ولا جوج على channel مختلف |
| `nrf_noack_pct` ≈ loss | المشكل فـ الذهاب. إلا noack ≈ 0 و loss عالي → المشكل فـ الرجوع (pong) |
| ping ما بانش فـ Grafana | `NRF_DEVICE_ID` ماشي مزاد بـ add-device.sh، ولا MQTT_HOST غالط |

## ⚖️ القانون (`SAFETY.md`)
- ghir بين أجهزتنا، فـ ISM 2.4 GHz (channel 0..83 → 2400–2483 MHz). الكود ما كيقبلش فوق 83.
- `p3` (MAX) ghir للمسافات الطويلة فـ range test، ماشي كـ default.
