// Project 01 — Blink
// الهدف: نتأكد بلي toolchain + board + USB خدامين.
#include <Arduino.h>

const int LED_PIN = 2;      // LED مدمج فأغلب ESP32 DevKit
const int DELAY_MS = 500;

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  Serial.println("PHYSICAL AI LAB — blink start");
}

void loop() {
  digitalWrite(LED_PIN, HIGH);
  Serial.println("LED ON");
  delay(DELAY_MS);
  digitalWrite(LED_PIN, LOW);
  Serial.println("LED OFF");
  delay(DELAY_MS);
}
