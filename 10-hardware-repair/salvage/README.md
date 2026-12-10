# ♻️ Salvage Lab — أدوات المختبر من الخردة

**القاعدة:** كل أداة كنصاوبوها خاصها تخدم مختبر حقيقي — ماشي غير ديكور.

## الترتيب
| # | الأداة | علاش | يعتمد على |
|---|---|---|---|
| S1 | [Lab Power Supply](01-lab-power-supply/) | تغذية آمنة لكل التجارب | — |
| S2 | [Fume Extractor](02-fume-extractor/) | الصحة مع مكواة 90W | S1 (12V) |
| S3 | [Inspection Station](03-inspection-station/) | صور = دليل `VERIFIED` | — |
| S4 | [Fan Tester](04-fan-tester/) | أول firmware كيستعمل الخردة + dataset | S1 (12V) |
| S5 | Mini CNC (DVD) | Motion control | A4988 ×2 (ناقصين) |

## شنو نستخرجو من كل جهاز؟
| الجهاز | ✅ نستعملو | ⚠️ / ❌ |
|---|---|---|
| Samsung R510 | مروحة 5V، heatsink، HDD SATA، RAM DDR2، speakers، keyboard | ⚠️ شخّصو قبل ([r510-diagnosis](../r510-diagnosis.md)). ❌ بطارية: ما تتفككش |
| Routers قدام | هوائيات (SMA/RP-SMA)، صندوق، LEDs، أزرار، **UART header** | — |
| شواحن لابتوب | **كاملين كما هما** = مصدر 19V DC | ❌ ما تحلهمش |
| DVD/CD | Stepper (bipolar)، DC motor، قضبان، تروس | ❌ ليزر: ما تشغلوش محلول |
| PC قديم | مراوح 12V، PSU كاملة (ATX → 12/5/3.3V)، كابلات | ❌ ما تحلش ATX PSU |

## تصحيحات مهمة
| الفكرة | المشكل | الحل |
|---|---|---|
| DVD stepper + ULN2003 | DVD = **bipolar** · ULN2003 = unipolar غير | A4988 / DRV8825 |
| مروحة لابتوب للشفاط | ضعيفة | مروحة PC 12V |
| Electronic load | MOSFET + حرارة = خطر حريق | لمن بعد، بتصميم حماية |
| مروحة 4-wire مباشرة على GPIO | pull-up داخلي ديال المروحة = 5V | Transistor (شوف S4) |
