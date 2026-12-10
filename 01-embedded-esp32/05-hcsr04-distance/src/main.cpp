// Project 05 — HC-SR04 Distance (ultrasound)
// الهدف: نقيسو الوقت بدقة (microseconds) ونحولوه لمسافة.
//
//   TRIG ──► pulse 10µs ──► الحساس كيصيفط 8 موجات 40kHz
//   ECHO ◄── HIGH طول ما الصوت كيمشي ويرجع
//   distance_cm = echo_us × 0.0343 / 2      (سرعة الصوت ~343 m/s، ذهاب + رجوع)
//
// ⚠️ ECHO = 5V → خاص voltage divider قبل GPIO34 (شوف README).
// Output CSV (tools/serial_logger.py):  millis,distance_cm,raw_cm
#include <Arduino.h>
#include "pins.h"

const int TRIG_PIN = PIN_HCSR04_TRIG;   // 25
const int ECHO_PIN = PIN_HCSR04_ECHO;   // 34 (input-only)
const unsigned long ECHO_TIMEOUT_US = 30000;   // ~5m — من بعد = ما رجع والو
const unsigned long READ_EVERY_MS   = 100;     // HC-SR04: ≥ 60ms بين قياسات
const int SAMPLES = 5;                         // median ديال 5 = كيحيد القفزات

float history[SAMPLES];
int filled = 0, idx = 0;
unsigned long lastRead = 0;

float measureCm() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  unsigned long us = pulseIn(ECHO_PIN, HIGH, ECHO_TIMEOUT_US);
  if (us == 0) return NAN;           // timeout
  return us * 0.0343f / 2.0f;
}

float median() {
  float tmp[SAMPLES];
  for (int i = 0; i < filled; i++) tmp[i] = history[i];
  for (int i = 1; i < filled; i++) {           // insertion sort (5 قيم)
    float v = tmp[i];
    int j = i - 1;
    while (j >= 0 && tmp[j] > v) { tmp[j + 1] = tmp[j]; j--; }
    tmp[j + 1] = v;
  }
  return tmp[filled / 2];
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  Serial.println("millis,distance_cm,raw_cm");   // CSV header
}

void loop() {
  if (millis() - lastRead < READ_EVERY_MS) return;
  lastRead = millis();

  float raw = measureCm();
  if (isnan(raw) || raw < 2 || raw > 400) {      // خارج المجال ديال الحساس
    Serial.println("ERR: no echo / out of range");
    return;
  }
  history[idx] = raw;
  idx = (idx + 1) % SAMPLES;
  if (filled < SAMPLES) filled++;

  Serial.printf("%lu,%.1f,%.1f\n", lastRead, median(), raw);
}
