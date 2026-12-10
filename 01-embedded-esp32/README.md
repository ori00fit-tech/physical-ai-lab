# 01 — Embedded ESP32

Framework: **Arduino على PlatformIO** (من بعد ESP-IDF).

| Project | المهارة | الحالة ([STATUS](../docs/STATUS.md)) |
|---|---|---|
| `01-blink` | GPIO output، Serial | `IMPLEMENTED` |
| `02-dht11-oled` | I2C، sensor، display | `IMPLEMENTED` |
| `03-pir-alarm` | Interrupts، debounce | `IMPLEMENTED` |
| `04-pwm-fade` | PWM (LEDC)، gamma | `IMPLEMENTED` |
| `05-hcsr04-distance` | Timing، pulseIn، voltage divider، median | `IMPLEMENTED` |
| `06-rfid-rc522` | SPI | `PLANNED` |
| `07-freertos-tasks` | Tasks، Queues | `PLANNED` |
| `08-wifi-mqtt` | Wi-Fi، MQTT → شوف `platform/firmware/lab-node` | `IMPLEMENTED` |
| `09-ota` | OTA updates | `PLANNED` |

## تشغيل أي مشروع
```bash
cd 01-embedded-esp32/01-blink
pio run -t upload
pio device monitor
```

## Pinout مرجعي (ESP32 DevKit 30-pin)
| الوظيفة | Pin |
|---|---|
| I2C SDA / SCL | 21 / 22 |
| SPI MOSI/MISO/SCK/SS | 23 / 19 / 18 / 5 |
| LED مدمج | 2 |
| Input only (لا output) | 34، 35، 36، 39 |
| ما تستعملهمش فالبداية | 6–11 (flash)، 0، 12 |
