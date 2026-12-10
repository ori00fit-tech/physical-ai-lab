# 10 — Hardware Repair & Salvage

**المعدات:** Samsung R510 · Soldering 90W · Multimeter · الخردة

## 🔧 Repair
| # | Project | الحالة |
|---|---|---|
| 01 | Samsung R510: تشخيص → [`r510-diagnosis.md`](r510-diagnosis.md) | `PLANNED` |
| 02 | Component identification | `PLANNED` |
| 03 | Power supply diagnosis (low voltage فقط) | `PLANNED` |
| 04 | Router hardware study (UART؟) | `PLANNED` |
| 05 | Custom PCB (KiCad) | `PLANNED` |

## ♻️ Salvage → أدوات للمختبر ([`salvage/`](salvage/))
| # | الأداة | الحالة |
|---|---|---|
| S0 | جرد الخردة → [`SALVAGE-INVENTORY.md`](salvage/SALVAGE-INVENTORY.md) | `PLANNED` |
| S1 | Lab Power Supply (19V → 5V + adjustable) | `PLANNED` |
| S2 | Fume extractor (12V fan + carbon) | `PLANNED` |
| S3 | PCB inspection station (S23 Ultra) | `PLANNED` |
| S4 | Fan tester (ESP32: PWM + RPM) | `IMPLEMENTED` (CI) |
| S5 | Mini CNC من DVD (خاص A4988 ×2) | `PLANNED` |

## ⚠️ قواعد
- ما نحلوش PSU مربوط بـ 220V.
- شخّص قبل ما تفكك: جهاز قابل للإصلاح > قطع غيار.
- بطاريات Li-ion (18650، بطارية لابتوب): ما تتفككش، ما تتثقبش، ما تتشحنش بلا BMS.
