# 📡 Wireless & RF — Wireless Observatory

**المعدات:** CC1101 ×3 · NRF24 ×2 · ESP32 (Wi-Fi مدمج)

جوج راديوهات ديالنا + الـ Wi-Fi ديال الدار → نفس المنصة (MQTT → Postgres → Grafana → 🤖 Lab Report).
البنية الكاملة: [`docs/wireless-architecture.md`](../docs/wireless-architecture.md).

| # | Project | Quest | الحالة |
|---|---|---|---|
| 01 | [NRF24 link quality](01-nrf24-link/): loss، RTT، retries (2.4 GHz) | 🎮 [LEARN](01-nrf24-link/LEARN.md) | 🟡 IMPLEMENTED |
| 02 | [CC1101 observatory](02-cc1101-observatory/): RSSI، noise floor، SNR، loss (433 MHz) | 🎮 [LEARN](02-cc1101-observatory/LEARN.md) | 🟡 IMPLEMENTED |
| 03 | [Wi-Fi observatory](03-wifi-observatory/): ازدحام الـ channels + signal ديال الـ router ديالنا (أرقام مجمعة ghir) | 🎮 [LEARN](03-wifi-observatory/LEARN.md) | 🟡 IMPLEMENTED |
| 04 | [ESP32 Wi-Fi spectrum (ESP-SDR)](04-esp32-sdr/): طيف 2.4 GHz بـ ESP32 بلا SDR خارجي، receive-only → CSV | — | ⬜ PLANNED (tool جاهز) |
| 05 | Range test (1m/5m/10m/20m) | مدمج فـ Quests 01/02 | ⬜ |
| 06 | Protocol comparison NRF24 vs CC1101 | Boss ديال Quest 02 | ⬜ |
| 07 | Wireless sensor network (3 nodes) | — | ⬜ |
| 08 | Offline wireless control | — | ⬜ |

- Dashboard: Grafana → **Wireless Observatory** (`platform/server/grafana/dashboards/wireless-observatory.json`).
- الشرح الأوتوماتيكي + تنبيه للهاتف: [`04-ai-hybrid/02-lab-report`](../04-ai-hybrid/02-lab-report/).

## ⚠️ القواعد (من `SAFETY.md`)
| ✅ مسموح | ❌ ممنوع |
|---|---|
| بين أجهزتنا ghir | تشويش (jamming) |
| 433.05–434.79 MHz، قدرة ضعيفة (0 dBm بالـ default) | capture / replay ديال إشارات الناس (تيليكوموند، بيبان، سيارات) |
| Wi-Fi: scan سلبي، **عدد** الشبكات ghir | تخزين SSID / MAC ديال الجيران، sniffing، deauth |

NRF24: زيد capacitor 10µF بين VCC و GND — بلاه كيطيح الاتصال.

> كل مشروع جديد: `mkdir 02-wireless-rf/NN-name` + نسخة من `docs/templates/experiment.md`.
