# Wireless & RF

**المعدات:** CC1101 ×3 · NRF24 ×2

| # | Project | الحالة |
|---|---|---|
| 01 | [NRF24 link quality](01-nrf24-link/) (جوج ESP32 → المنصة) · 🎮 [Quest](01-nrf24-link/LEARN.md) | 🟡 IMPLEMENTED |
| 02 | CC1101 link Sub-GHz | ⬜ |
| 03 | Packet loss analyzer | 🟡 مدمج فـ 01 (`nrf_loss_pct`) |
| 04 | Latency measurement | 🟡 مدمج فـ 01 (`nrf_rtt_ms`) |
| 05 | Range test (1m/5m/10m/20m) | ⬜ |
| 06 | Protocol comparison NRF24 vs CC1101 | ⬜ |
| 07 | Wireless sensor network (3 nodes) | ⬜ |
| 08 | Offline wireless control | ⬜ |

⚠️ غير بين أجهزتنا، فترددات وقدرات مسموحة (شوف SAFETY.md).
NRF24: زيد capacitor 10µF بين VCC و GND — بلاه كيطيح الاتصال.

> كل مشروع جديد: `mkdir 02-wireless-rf/NN-name` + نسخة من `docs/templates/experiment.md`.
