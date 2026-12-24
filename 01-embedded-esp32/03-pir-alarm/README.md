# 03 — PIR Alarm

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال L4 (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

## Wiring
| القطعة | Pin | ESP32 |
|---|---|---|
| PIR (HC-SR501) | VCC / GND / OUT | 5V(VIN) / GND / GPIO 27 |
| Buzzer (active) | + / − | GPIO 26 / GND |

> OUT ديال HC-SR501 = 3.3V → آمن على ESP32.

## مفاهيم
| المفهوم | فين |
|---|---|
| Interrupt / ISR | `attachInterrupt` |
| `volatile` | متغير كيتبدل وسط ISR |
| Non-blocking | `millis()` بلاصة `delay()` |

## تحديات
- [ ] بدّل potentiometers ديال PIR (sensitivity / time) وسجّل الفرق
- [ ] زيد زر ARM/DISARM
- [ ] سجّل الأحداث → من بعد نصيفطوهم بـ MQTT (الشهر 3)
