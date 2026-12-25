# 📦 Inventory

> **قاعدة:** نستعملو اللي عندنا (المعدات + الخردة + Oracle) قبل ما نشريو أي حاجة.
>
> | الرمز | المعنى |
> |---|---|
> | ✅ | مؤكد (من وصف المنتج) |
> | 🔍 | خاصو يتأكد بالعين / بالقياس على القطعة نفسها |

## Compute
| الجهاز | العدد | الموديل | الدور |
|---|---|---|---|
| ESP32 — ELEGOO ESP-32 (USB-C، CP2102) | 2 | ✅ Dual-core، Wi-Fi + BT · 🔍 الـ module (WROOM-32؟ 32E؟) وعدد الـ pins (30؟ 38؟) | #2-3 RF |
| ESP32 — ELEGOO ESP-32 Super Starter Kit (USB-C، CP2102) | 2 | 🔍 نفس الشي | #1 Sensors (Lab Node) · #4 Control |
| Oracle Cloud VPS | 1 | ARM64 Ubuntu (Free Tier) · 🔍 شحال من OCPU و RAM | DB + MQTT + AI |
| PS4 Slim | 1 | CachyOS | Linux lab · server ديال Phase 1 |
| Mecool KM7 SE | 1 | Android TV | شاشة Dashboard |
| Galaxy S23 Ultra | 1 | — | إدارة + تنبيهات |
| Samsung R510 | 1 | — | مشروع إصلاح |

### 🔍 ESP32: كيفاش تعرف الموديل (5 دقايق)
| التحقق | فين | علاش مهم |
|---|---|---|
| الكتابة على الغطا المعدني | `ESP32-WROOM-32` / `32E` / `32D` | WROVER = GPIO16/17 محجوزين (fan tester) |
| عدد الـ pins | حسبهم: 30 ولا 38 | `shared/include/pins.h` مكتوب لـ 30-pin |
| الـ chip ديال USB | CP2102 ✅ | Driver: Silicon Labs CP210x (macOS/Windows) |
| Test سريع | `pio run -d 01-embedded-esp32/01-blink -t upload` | L1 ✅ |

## Wireless
| القطعة | العدد | المواصفات | ملاحظة |
|---|---|---|---|
| CC1101 (AYWHP، SMA antenna) | 3 | ✅ **433 MHz** · 1.9–3.6V DC | ⚠️ **3.3V فقط** · 433 MHz = ISM: قدرة ضعيفة، ghir بين أجهزتنا (`SAFETY.md`) |
| NRF24L01+PA+LNA (SMA antenna) | 2 | ✅ 2.4 GHz · PA+LNA (مدى طويل) | ⚠️ كيجبد تيار بزاف ملي كيصيفط → شوف ⬇️ |
| Pigtail SMA female → U.FL (RG178، 20cm) | 5 | ✅ | antenna خارجية لـ module فيه U.FL |

### ⚠️ NRF24 PA+LNA: التغذية (بلا شراء)
| المشكل | الحل باللي عندك |
|---|---|
| 3.3V ديال ESP32 ضعيف للـ PA → packets كيضيعو / reset | **Buck #2 مضبوط على 3.3V** (قيسو بالـ Multimeter **قبل** ما تربط) |
| Noise فـ التغذية | Capacitor 10µF–100µF بين VCC و GND، قريب بزاف من الـ module (كاين فـ الخردة / الـ kits) |
| Module سخون ولا ما كيجاوبش | GND مشترك بين Buck و ESP32 |

## Tools
| الأداة | المواصفات | ملاحظة |
|---|---|---|
| Logic Analyzer (8CH، USB) | ✅ 24 MHz · UART / SPI / I2C | PulseView (sigrok) · driver: fx2lafw |
| Soldering station (BILIPLE 21-in-1) | ✅ 90W · 180–480°C · 5 رؤوس · pump · solder 100g | Lab 02 |
| Multimeter (جا مع الـ kit ديال اللحام) | 🔍 الموديل والـ fuse ديال mA | ⚠️ ghir 3.3V / 5V / 12V ديال المختبر — **ماشي 220V** |
| DC-DC Buck × 2 (Hailege) | ✅ In 7–35V · Out 1.25–30V · 3A max | 🔍 الـ chip (LM2596؟ مكتوب عليه) · ⚠️ ضبط الجهد **بلا load** وقيسو قبل |
| Silicone soldering mat | ✅ 30×20 cm · 500°C · magnetic | |
| Precision screwdriver set (59 pcs) | ✅ Torx T2–T8 + Phillips | R510 + الخردة |

### Bucks: شكون لمن؟
| Buck | الجهد | لـ |
|---|---|---|
| #1 | 5V | ESP32 (VIN) + HC-SR04 + PIR · ولا S1 (Lab power supply) |
| #2 | 3.3V | NRF24 PA+LNA (Wireless) · من بعد 12V للشفاط |

## Starter kits × 2 (ELEGOO ESP-32 Super Starter Kit)
🔍 علّم ✅ من الـ contents list فـ الـ tutorial ديال ELEGOO (PDF) ولا من العلبة:
- [ ] DHT11 · [ ] PIR · [ ] HC-SR04 · [ ] LDR
- [ ] SG90 servo · [ ] Stepper + ULN2003 · [ ] DC motor
- [ ] OLED (I2C؟ 0x3C؟) · [ ] RC522 · [ ] Relay · [ ] Buzzer
- [ ] Breadboard · [ ] Jumper wires · [ ] مقاومات (220Ω، 1kΩ، 10kΩ) · [ ] LEDs · [ ] Capacitors

> ✅ ملي يكون DHT11 + ESP32 + (OLED اختياري) → عندك كلشي لـ **أول تشغيل حقيقي** (ESP32 → Oracle → Grafana).

## ناقصين (ما نشريوهمش دابا)
| المعدة | لأي مشروع | بديل باللي عندك |
|---|---|---|
| Camera / ESP32-CAM | Computer Vision | — (من بعد) |
| RTL-SDR | Spectrum analysis | CC1101 band scan (`s` فـ [02-cc1101-observatory](02-wireless-rf/02-cc1101-observatory/)) · طيف 2.4 GHz بـ ESP-SDR ([04-esp32-sdr](02-wireless-rf/04-esp32-sdr/)) |
| NanoVNA | Antennas | Range test بـ NRF24 / CC1101 + RSSI |
| INA219 | Energy monitoring | Multimeter فـ series (mA) + CSV يدوي |
