# 02 — DHT11 + OLED

## Wiring
| القطعة | Pin القطعة | ESP32 |
|---|---|---|
| DHT11 | VCC / GND / DATA | 3V3 / GND / GPIO 4 |
| OLED | VCC / GND | 3V3 / GND |
| OLED | SDA / SCL | GPIO 21 / GPIO 22 |

> DHT11 بلا module (4 pins)؟ زيد 10kΩ pull-up بين DATA و VCC.

## تحديات
- [ ] **Logic Analyzer:** CH0=SDA، CH1=SCL، decoder I2C فـ PulseView → شوف address 0x3C
- [ ] سجّل CSV ساعة كاملة → `08-data-science/` (أول dataset!)
- [ ] قارن DHT11 مع thermometer آخر: شحال الفرق؟
- [ ] Min/Max على الشاشة
