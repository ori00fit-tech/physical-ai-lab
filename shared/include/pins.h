// pins.h — Pin map مشترك لكل مشاريع المختبر (ESP32 DevKit 30-pin)
// بدّل هنا مرة وحدة، وكل المشاريع كتاخد التغيير.
#pragma once

// ---- Onboard
#define PIN_LED_BUILTIN   2

// ---- I2C (OLED, sensors)
#define PIN_I2C_SDA       21
#define PIN_I2C_SCL       22
#define OLED_I2C_ADDR     0x3C   // جرّب 0x3D إلا ما خدمش

// ---- SPI (RC522, NRF24, CC1101)
#define PIN_SPI_MOSI      23
#define PIN_SPI_MISO      19
#define PIN_SPI_SCK       18
#define PIN_SPI_SS        5

// ---- NRF24L01 (SPI أعلاه + هادو)
#define PIN_NRF_CSN       PIN_SPI_SS
#define PIN_NRF_CE        33

// ---- CC1101 (نفس SPI bus، ولكن CSN خاص بيه)
// ⚠️ كل module على نفس الـ bus خاصو CSN مستقل. إلا تشاركو CSN → جوج كيجاوبو
//    مع بعض على MISO وكيتخلطو البيانات. GPIO 15 = strapping pin ولكن مزيان كـ CS
//    (كيبقى HIGH ملي الـ module ما مختارش، وهادا هو اللي بغينا فـ الـ boot).
#define PIN_CC_CSN        15
#define PIN_CC_GDO0       14   // "packet وصل"

// ---- Sensors
#define PIN_DHT           4
#define PIN_PIR           27
#define PIN_HCSR04_TRIG   25
#define PIN_HCSR04_ECHO   34     // input-only pin ⚠️ ECHO = 5V → خاص voltage divider

// ---- Outputs
#define PIN_BUZZER        26
#define PIN_SERVO         13
#define PIN_RELAY         32

// ---- Serial
#define SERIAL_BAUD       115200
