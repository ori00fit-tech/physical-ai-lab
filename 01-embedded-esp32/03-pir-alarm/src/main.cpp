// Project 03 — PIR Alarm (Interrupt-based)
// كنستعملو interrupt بلاصة polling: ESP32 كيتنبه غير ملي كاين حركة.
#include <Arduino.h>
#include "pins.h"

const int PIR_PIN    = PIN_PIR;
const int BUZZER_PIN = PIN_BUZZER;
const int LED_PIN    = PIN_LED_BUILTIN;
const unsigned long ALARM_MS  = 3000;
const unsigned long WARMUP_MS = 30000;   // PIR خاصو ~30s يستقر

volatile bool motionFlag = false;
unsigned long alarmAt = 0;
bool alarmOn = false;
unsigned long eventCount = 0;

void IRAM_ATTR onMotion() {   // ISR: قصيرة بزاف، غير flag
  motionFlag = true;
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIR_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_PIN, OUTPUT);

  Serial.println("PIR warming up (30s)...");
  delay(WARMUP_MS);
  attachInterrupt(digitalPinToInterrupt(PIR_PIN), onMotion, RISING);
  Serial.println("Armed.");
}

void loop() {
  if (motionFlag) {
    motionFlag = false;
    eventCount++;
    alarmAt = millis();
    alarmOn = true;
    Serial.printf("MOTION #%lu at %lu ms\n", eventCount, millis());
  }

  // millis() - start: صحيح حتى بعد overflow (~49 يوم)
  if (alarmOn && millis() - alarmAt >= ALARM_MS) alarmOn = false;
  bool active = alarmOn;
  digitalWrite(LED_PIN, active);
  digitalWrite(BUZZER_PIN, active && ((millis() / 200) % 2));  // beep متقطع
}
