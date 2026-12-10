// Project 02 — DHT11 + OLED
// كيقرا الحرارة والرطوبة وكيعرضهم على OLED + Serial (CSV للتحليل من بعد).
#include <Arduino.h>
#include <Wire.h>
#include <DHT.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define DHT_PIN   4
#define DHT_TYPE  DHT11
#define OLED_W    128
#define OLED_H    64
#define OLED_ADDR 0x3C   // إلا ما خدمش جرّب 0x3D

DHT dht(DHT_PIN, DHT_TYPE);
Adafruit_SSD1306 oled(OLED_W, OLED_H, &Wire, -1);

const unsigned long READ_EVERY_MS = 2000;  // DHT11 ما كيقبلش أسرع من 1s
unsigned long lastRead = 0;

void setup() {
  Serial.begin(115200);
  dht.begin();
  Wire.begin(21, 22);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    Serial.println("ERR: OLED not found — check wiring/address");
  }
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  Serial.println("millis,temp_c,humidity");   // header CSV
}

void loop() {
  if (millis() - lastRead < READ_EVERY_MS) return;
  lastRead = millis();

  float h = dht.readHumidity();
  float t = dht.readTemperature();
  if (isnan(h) || isnan(t)) {
    Serial.println("ERR: DHT read failed");
    return;
  }

  Serial.printf("%lu,%.1f,%.1f\n", lastRead, t, h);

  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.println("PHYSICAL AI LAB");
  oled.setTextSize(2);
  oled.setCursor(0, 20);
  oled.printf("%.1f C\n", t);
  oled.printf("%.0f %%", h);
  oled.display();
}
