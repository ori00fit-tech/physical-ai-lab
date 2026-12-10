// Project 04 — PWM Fade (LEDC)
// الهدف: نفهمو PWM: ESP32 ما عندوش "نص جهد"، كيشعل ويطفي بسرعة بزاف.
// العين كتشوف المتوسط → الضو كيبان كينقص ولا كيزيد.
//
// Wiring: والو (LED مدمج على GPIO2).
// Serial (115200):  m = بدّل الـ mode   ·   0..100 = duty ثابت %
//   mode 1  linear    : duty كيطلع بنفس السرعة (غادي تلاحظ بلي ماشي "smooth")
//   mode 2  breathing : نفس الشي مع gamma correction (العين ماشي linear!)
//   mode 3  heartbeat : جوج نبضات وسكتة
#include <Arduino.h>
#include <math.h>
#include "pins.h"

const int LED_PIN = PIN_LED_BUILTIN;
const uint32_t PWM_FREQ = 5000;    // 5 kHz: بزاف على العين (~60 Hz)
const uint8_t  PWM_BITS = 10;      // 0..1023
const uint32_t PWM_MAX  = (1 << PWM_BITS) - 1;
const unsigned long PERIOD_MS = 3000;   // دورة كاملة (طلوع + هبوط)

int mode = 1;          // 1..3، ولا 0 = duty ثابت
int fixedPct = 0;

void pwmBegin() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(LED_PIN, PWM_FREQ, PWM_BITS);
#else
  ledcSetup(0, PWM_FREQ, PWM_BITS);
  ledcAttachPin(LED_PIN, 0);
#endif
}

void pwmWrite(uint32_t duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(LED_PIN, duty);
#else
  ledcWrite(0, duty);
#endif
}

// 0.0 → 1.0 → 0.0 فـ PERIOD_MS (triangle)
float triangle(unsigned long now) {
  float t = (now % PERIOD_MS) / (float)PERIOD_MS;
  return t < 0.5f ? t * 2 : (1 - t) * 2;
}

float brightness(unsigned long now) {
  switch (mode) {
    case 1: return triangle(now);                         // linear
    case 2: return powf(triangle(now), 2.2f);             // gamma 2.2
    case 3: {                                             // heartbeat
      unsigned long t = now % 1200;
      if (t < 120)             return 1.0f;
      if (t >= 250 && t < 370) return 0.6f;
      return 0.0f;
    }
    default: return fixedPct / 100.0f;
  }
}

void handleSerial() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (cmd == "m") {
    mode = mode >= 3 ? 1 : mode + 1;
    Serial.printf("mode %d\n", mode);
  } else if (cmd.length() && isDigit(cmd[0])) {
    mode = 0;
    fixedPct = constrain(cmd.toInt(), 0, 100);
    Serial.printf("fixed %d%% (duty %lu/%lu)\n", fixedPct,
                  (unsigned long)(fixedPct * PWM_MAX / 100), (unsigned long)PWM_MAX);
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pwmBegin();
  Serial.println("PWM fade — كتب m (mode) ولا 0..100 (duty %)");
  Serial.printf("mode %d\n", mode);
}

void loop() {
  handleSerial();
  pwmWrite((uint32_t)(brightness(millis()) * PWM_MAX));
  delay(5);   // ~200 update/s — كافي للعين
}
