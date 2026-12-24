# 01 — Blink

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال L1 (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

| | |
|---|---|
| Wiring | والو (LED مدمج على GPIO2) |
| Upload | `pio run -t upload` |
| Monitor | `pio device monitor` |

## تحديات
- [ ] بدّل السرعة لـ 100ms
- [ ] LED خارجي على GPIO 4 (مع 220Ω)
- [ ] SOS بالـ Morse
- [ ] قيس الجهد على GPIO بالـ Multimeter: HIGH = ؟ V

## مشاكل معروفة
| المشكل | الحل |
|---|---|
| Port ما بانش | Driver CP2102 / CH340، كابل data ماشي ghir charge |
| `Connecting.....` | ضغط BOOT ملي يبدا upload |
