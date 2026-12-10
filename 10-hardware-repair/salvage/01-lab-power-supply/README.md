# S1 — Lab Power Supply (من شاحن لابتوب)

**الحالة:** `PLANNED`

## الفكرة
```
220V ─► [شاحن لابتوب، مسدود] ─► 19V DC ─► fuse 3A ─┬─► Buck #1 ─► 5V fixed   (ESP32 VIN، servos)
                                                   └─► Buck #2 ─► 3.3–12V   (fan 12V، تجارب)
```
220V كيبقى وسط الشاحن الأصلي المسدود. حنا كنخدمو غير بـ DC منخفض.

## المكونات
| القطعة | من فين | ملاحظة |
|---|---|---|
| شاحن لابتوب 19V | الخردة | P1 فـ inventory |
| Buck converter ×2 | عندك | LM2596 غالباً: input ≤ 40V، **~2A** فعلياً |
| DC jack female | Router قديم / شراء | يطابق plug الشاحن |
| Fuse holder + fuse 3A | شراء (رخيص) | أول حاجة بعد الـ jack |
| Schottky 1N5822 | اختياري | حماية من polarity معكوسة |
| Voltmeter صغير (0–30V) | اختياري | على Buck #2 |
| Banana / terminal blocks | Router / شراء | الخرجات |
| صندوق | Router قديم | بلاستيك = عازل |

## الخطوات
| # | الخطوة | ✅ تأكد |
|---|---|---|
| 1 | قيس الشاحن بلا حمل | 19–20V، polarity مكتوبة فـ inventory |
| 2 | ركّب jack → fuse → جوج Bucks (parallel) | Continuity: ما كاينش short بين + و − |
| 3 | شعّل **بلا حمل**، دوّر pot ديال Buck #1 حتى **5.0V** | Multimeter على الخرجة |
| 4 | Buck #2 → 3.3V، من بعد 12V | Multimeter |
| 5 | حمل صغير: LED + 220Ω | الجهد ما طاحش |
| 6 | حمل حقيقي: ESP32 على VIN (5V) | ESP32 كيبوطي عادي |
| 7 | 15 دقيقة بحمل → لمس الـ Bucks | سخونين شوية = عادي. حارين بزاف = حمل كثير |

## ⚠️
| ✅ | ❌ |
|---|---|
| ضبط الجهد **قبل** ما تربط أي حاجة | تربط ESP32 وانت كتدوّر pot |
| ESP32 من 5V → VIN | 5V → pin 3V3 |
| Fuse قبل كلشي | Bucks بلا fuse (ما فيهمش current limit) |
| Servos/motors على خرجة منفصلة + GND مشترك | Servo من pin 3V3 ديال ESP32 |

## Done
- [ ] 5V ثابت ±0.1V تحت حمل ESP32
- [ ] Buck #2 كيعطي 3.3V و 12V
- [ ] صورة + أرقام فـ experiment → `TESTED`
