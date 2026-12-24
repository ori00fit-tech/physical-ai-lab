# 05 — HC-SR04 Distance 🦇

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال L7 (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

**الحالة:** `IMPLEMENTED` (CI) · **الوقت:** ~1 ساعة · **يعتمد على:** Lab 01 (Multimeter)

## الفكرة
الحساس كيصيفط صوت (40kHz ما كنسمعوهش) وكيتسنى الصدى، بحال الخفاش.

| المرحلة | شنو كيوقع |
|---|---|
| 1 | ESP32 كيعطي TRIG pulse ديال 10µs |
| 2 | الحساس كيصيفط 8 موجات صوتية |
| 3 | ECHO كيولي HIGH حتى يرجع الصدى |
| 4 | `distance = µs × 0.0343 / 2` |

## Wiring
| HC-SR04 | ESP32 |
|---|---|
| VCC | **5V** (VIN) |
| GND | GND |
| TRIG | GPIO 25 (3.3V كافية) |
| ECHO | GPIO 34 **عبر divider** ⬇️ |

```
ECHO (5V) ──[1kΩ]──┬──► GPIO 34
                   [2kΩ]
                    │
                   GND          5V × 2k/(1k+2k) = 3.3V ✅
```
> ⚠️ بلا divider، 5V كتدخل لـ GPIO (max 3.3V) → ممكن تحرق الـ pin.
> ✅ قبل ما تربط: قيس النقطة الوسطى بالـ Multimeter ملي ECHO = 5V.
> ماعندكش 2kΩ؟ جوج ديال 1kΩ فـ series.

## تشغيل
```bash
cd 01-embedded-esp32/05-hcsr04-distance
pio run -t upload && pio device monitor
python tools/serial_logger.py --port /dev/ttyUSB0 --name distance --minutes 2   # CSV
```
| العمود | المعنى |
|---|---|
| `raw_cm` | قياس واحد (فيه قفزات) |
| `distance_cm` | median ديال آخر 5 (مستقر) |

## تحديات
- [ ] **مسطرة:** قيس 10 / 30 / 50 / 100 cm. شحال الخطأ (%)؟ كتبها فـ experiment.
- [ ] قارن `raw_cm` و `distance_cm` فـ CSV. شحال من قفزة حيّد الـ median؟
- [ ] جرب على **قماش** و **حيط** و **زاوية 45°**. علاش كيتبدل؟
- [ ] **🏆 Parking sensor:** Buzzer (GPIO 26) كيصفر أسرع كل ما قربتي (< 50cm).
- [ ] **Logic Analyzer:** TRIG و ECHO. قيس طول ECHO بيدك وقارن مع Serial.

## مشاكل معروفة
| المشكل | الحل |
|---|---|
| ديما `ERR: no echo` | VCC خاصو 5V ماشي 3.3V · شوف الـ divider |
| قيم عشوائية | حتى حاجة قدام الحساس؟ أقل من 2cm = ما كيقيسش |
| نفس القيمة ديما | ECHO مربوط بـ pin غالط |
