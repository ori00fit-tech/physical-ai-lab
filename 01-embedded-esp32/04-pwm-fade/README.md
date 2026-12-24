# 04 — PWM Fade 🌗

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال L3 (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

**الحالة:** `IMPLEMENTED` (CI) · **الوقت:** ~45 دقيقة · **Wiring:** والو

## الفكرة فـ 3 نقاط
- GPIO كيعرف ghir جوج حالات: **0V** ولا **3.3V**.
- PWM = نشعلو ونطفيو **5000 مرة فالثانية**.
- **Duty** = نسبة الوقت اللي كيكون فيه ON → العين كتشوف المتوسط.

| Duty | الجهد المتوسط | شنو كتشوف |
|---|---|---|
| 0% | 0V | طافي |
| 25% | ~0.8V | ضعيف |
| 50% | ~1.65V | متوسط |
| 100% | 3.3V | كامل |

## تشغيل
```bash
cd 01-embedded-esp32/04-pwm-fade
pio run -t upload && pio device monitor
```
| كتب فـ monitor | النتيجة |
|---|---|
| `m` | mode جديد: linear → breathing → heartbeat |
| `0` .. `100` | duty ثابت (%) |

## تحديات
- [ ] **عينك:** قارن mode 1 و mode 2. شكون "smooth" كثر؟ علاش؟ (gamma)
- [ ] **Multimeter (Lab 01):** قيس GPIO2 فـ `25` و `50` و `100`. واش القيمة = 3.3 × duty؟
- [ ] **Logic Analyzer:** شوف الموجة فـ PulseView. قيس الـ frequency والـ duty.
- [ ] بدّل `PWM_FREQ` لـ `20` Hz. شنو وقع؟ (flicker)
- [ ] LED خارجي على GPIO 25 + مقاومة 220Ω، وبدّل `LED_PIN`.

## شنو تعلمت؟
| المفهوم | فين غادي تلقاه من بعد |
|---|---|
| PWM / duty | Servo (Robotics)، مروحة (`10-hardware-repair/salvage/04-fan-tester`) |
| Gamma correction | Dashboards، شاشات |
| Non-blocking loop (`millis()`) | Lab Node |
