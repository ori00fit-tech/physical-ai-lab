# S4 — Fan Tester (PWM + RPM)

**الحالة:** `IMPLEMENTED` (CI) · **يعتمد على:** S1 (12V)

## شنو كيعلّمك
| المفهوم | فين |
|---|---|
| PWM 25kHz (LEDC) | التحكم فالسرعة |
| Interrupts + فلتر noise | قياس RPM |
| Open-collector + pull-up | Tach و PWM |
| Level shifting بـ transistor | حماية GPIO من 5V |

## سلوك مروحة 4-wire
| السلك (غالباً) | اللون | الدور |
|---|---|---|
| 1 | أسود | GND |
| 2 | أصفر/أحمر | +12V |
| 3 | أخضر | Tach (2 pulses/tour، open-collector) |
| 4 | أزرق | PWM (pull-up **5V** داخل المروحة) |
> الألوان كتختلف — تأكد من datasheet ولا شوف pinout ديال connector.

## Wiring
```
S1 12V ───────────────► Fan +12V
GND (S1 + ESP32) ─────► Fan GND

ESP32 GPIO16 ─[1kΩ]─► B  NPN (S8050 / 2N2222)
                      C ──► Fan PWM (أزرق)
                      E ──► GND

3V3 ─[10kΩ]─┬─► ESP32 GPIO17
            └── Fan Tach (أخضر)
```
| علاش؟ | |
|---|---|
| NPN | PWM ديال المروحة فيه 5V — ما يدخلش لـ GPIO (3.3V max) |
| `PWM_INVERTED = true` | NPN كيقلب الإشارة، الكود كيصلحها |
| 10kΩ لـ 3V3 | Tach open-collector → خاص pull-up، و 3V3 آمن |
| GND مشترك | بلاه القياس غالط |
| ⚠️ WROVER | GPIO16/17 محجوزين لـ PSRAM → استعمل 33 (PWM) و 14 (Tach) وبدّلهم فـ `main.cpp` |

**مروحة 3-wire؟** ما فيهاش PWM — RPM غير. **مروحة 2-wire؟** ما فيها لا PWM لا RPM.

## الاستعمال
```bash
pio run -t upload && pio device monitor
# كتب: 30   → 30%
# كتب: s    → sweep
```
Dataset ديال المنحنى (الـ logger كيشد الـ port، يعني ما تقدرش تكتب `s`):
1. فـ `src/main.cpp`: `AUTO_SWEEP_ON_BOOT = true` → upload
2. ```bash
   python tools/serial_logger.py --port /dev/ttyUSB0 --name fan-sweep --minutes 1
   ```
3. ضغط **EN/RST** ديال ESP32 → sweep كيبدا بعد 3s (~45s)

## الأسئلة
- [ ] شحال الـ RPM عند 0%؟ (بزاف ديال المراوح ما كيوقفوش كاملين)
- [ ] واش العلاقة duty→RPM خطية؟ (رسمها فـ `08-data-science`)
- [ ] شحال الـ RPM الأقصى؟ قارنو مع label

## Done
- [ ] RPM ثابت (±5%) عند duty ثابت
- [ ] Sweep كامل → CSV → رسم → `VERIFIED`
