# 01 — Embedded ESP32

Framework: **Arduino على PlatformIO** (من بعد ESP-IDF).

| Project | المهارة | الحالة |
|---|---|---|
| `01-blink` | GPIO output، Serial | ⬜ |
| `02-dht11-oled` | I2C، sensor، display | ⬜ |
| `03-pir-alarm` | Interrupts، debounce | ⬜ |
| `04-pwm-fade` | PWM (LEDC) | ⬜ |
| `05-hcsr04-distance` | Timing، pulseIn | ⬜ |
| `06-rfid-rc522` | SPI | ⬜ |
| `07-freertos-tasks` | Tasks، Queues | ⬜ |
| `08-wifi-mqtt` | Wi-Fi، MQTT | ⬜ الشهر 3 |
| `09-ota` | OTA updates | ⬜ |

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
