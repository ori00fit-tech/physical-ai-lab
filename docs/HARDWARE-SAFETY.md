# ⚡ Hardware Safety & Wiring — قبل أول ضو

> اقرا هادي **قبل** كل اختبار فـ [`HARDWARE-VALIDATION.md`](HARDWARE-VALIDATION.md). القواعد العامة: [`SAFETY.md`](../SAFETY.md).
> الـ pins كاملين جايين من [`shared/include/pins.h`](../shared/include/pins.h). السجل ديال كل board: [`config/devices.yaml`](../config/devices.yaml).

## 🔋 الجهد ديال كل module
| Module | VCC | الـ GPIO ديالو | ⚠️ |
|---|---|---|---|
| ESP32 DevKit | 5V فـ VIN (USB) · ولا 3.3V فـ 3V3 | **3.3V max** | ما تعطيش 5V لحتى GPIO |
| NRF24L01+PA+LNA | **3.3V** (1.9–3.6) | 3.3V (يقبل 5V فـ SPI، ولكن ما نحتاجوهاش) | 5V فـ VCC = module محروق |
| CC1101 | **3.3V** (1.9–3.6) | 3.3V | 5V فـ VCC = module محروق |
| DHT11 | 3.3–5V | data = نفس VCC | خليه على 3.3V |
| HC-SR04 | 5V | ECHO = **5V** | ECHO → voltage divider → GPIO 34 |

## 🔌 Wiring
### Board A: NRF24 (`nrf-ping` / `nrf-pong`)
| NRF24 | ESP32 |
|---|---|
| VCC | 3.3V من **Buck #2** (ماشي 3V3 ديال ESP32: الـ PA كيجبد تيار بزاف) + capacitor 10–100µF قريب |
| GND | GND (**مشترك** مع ESP32 و Buck) |
| CSN | GPIO 5 |
| CE | GPIO 33 |
| SCK / MOSI / MISO | GPIO 18 / 23 / 19 |

### Board B: CC1101 (`cc-beacon` / `cc-observer`)
| CC1101 | ESP32 |
|---|---|
| VCC | 3V3 ديال ESP32 (0 dBm = تيار قليل) |
| GND | GND |
| CSN | **GPIO 15** |
| GDO0 | GPIO 14 (**ضروري**: بلاه `SendData` كيعلق → watchdog reboot) |
| SCK / MOSI / MISO | GPIO 18 / 23 / 19 |

### جوج modules فـ نفس الـ board (من بعد)
| الإشارة | NRF24 | CC1101 | مشترك؟ |
|---|---|---|---|
| SCK / MOSI / MISO | 18 / 23 / 19 | 18 / 23 / 19 | ✅ نفس الـ SPI bus |
| **CSN** | **5** | **15** | ❌ **خاص كل واحد CSN ديالو** |
| CE / GDO0 | 33 | 14 | ❌ |

**علاش CSN مستقل؟** CSN = "نتا، سمعني". إلا جوج modules عندهم نفس CSN، بجوج كيجاوبو فـ نفس الوقت على MISO → بيانات مخلطة، ولا module ما كيتعرفش. قبل v0.7.1 كانو بجوج على GPIO 5. دابا CC1101 على 15.

## 📍 GPIO: اللي خاصك تعرف
| GPIO | الدور فـ المختبر | ملاحظة |
|---|---|---|
| 0, 2, 5, 12, 15 | 2 = LED · 5 = NRF CSN · 15 = CC CSN | **strapping pins**: الحالة ديالهم فـ الـ boot مهمة. 5 و 15 كـ CSN = HIGH ملي ما مختارينش → مزيان. **12 ما تستعملوش** (HIGH فـ الـ boot = flash voltage غالط) |
| 6–11 | — | flash ديال الـ ESP32. **ممنوع** |
| 34–39 | 34 = HC-SR04 ECHO | **input ghir**، بلا pull-up داخلي |
| 16, 17 | — | فـ WROVER (PSRAM) مستعملين. تجنبهم |

الأداة `python tools/registry_check.py` كتقلب على تعارض الـ pins فـ كل board مسجلة فـ `config/devices.yaml`.

## ✅ قبل ما تشعل (كل مرة كتبدل الخيوط)
| # | الفحص | كيفاش | إلا فشل |
|---|---|---|---|
| 1 | Short بين VCC و GND | Multimeter 🔊 continuity، **بلا ضو** | ما تشعلش. قلب على خيط ولا قطرة لحام |
| 2 | Continuity ديال كل خيط | من pin ديال ESP32 حتى pin ديال الـ module | بدل الخيط |
| 3 | الجهد ديال الـ Buck | قيسو **بلا load** قبل ما تربط (3.3V ± 0.1) | ضبطو بالـ potentiometer |
| 4 | GND مشترك | ESP32 + Buck + module: continuity بين الـ GND كاملين | بلا GND مشترك = SPI كيخرف |
| 5 | الهوائي مركب | قبل **أي** إرسال (NRF24 `ping`، CC1101 `beacon`) | إرسال بلا هوائي يقدر يضر الـ PA |
| 6 | أول ضو | USB ghir، صبعك قريب: ريحة؟ سخانة؟ → قطع فوراً | — |
| 7 | Serial | `pio device monitor` → `# link … boot_reason 1` | شوف الجدول لتحت |

## 🩺 boot_reason: علاش الـ ESP32 عاود تشعل؟
كل جهاز كيصيفط `boot_reason` لـ Grafana. القيم ديال `esp_reset_reason()`:

| القيمة | المعنى | السبب الغالب فـ المختبر |
|---|---|---|
| 1 | Power-on | عادي (شعلتيه) |
| 3 | Software reset | upload جديد |
| 4 | Panic (crash) | bug فـ الكود → Serial فيه backtrace |
| 6 | Task watchdog | الـ loop علق > 5 s (مثلاً GDO0 ديال CC1101 ما مربوطش) |
| 9 | **Brownout** | التغذية طاحت: NRF24 PA على 3V3 ديال ESP32، ولا USB ضعيف |

## 📡 قبل أي إرسال RF
- 433 MHz: غير 433.05–434.79 MHz، 0 dBm بالـ default. **تحقق من قواعد ANRT** قبل ما تزيد القدرة.
- 2.4 GHz (NRF24): قدرة منخفضة فـ الدار (`p0`/`p1` كافيين على 1–10 m).
- غير بين أجهزتنا. بلا jamming، بلا replay (`SAFETY.md`).
