// ============================================================
//  S4 — Fan Tester: PWM 25kHz + RPM (tachometer)
//  مروحة PC 4-wire (غالباً 12V) ولا مروحة لابتوب.
//  ⚠️ الجهد = اللي مكتوب على الملصق، ماشي "غالباً". شوف README → "قبل ما تربط".
//
//  Serial commands (115200):
//    0..100   → duty %
//    s        → sweep 0→100% (كل 10%، 4s) = منحنى duty→RPM
//
//  Output CSV (tools/serial_logger.py):  millis,duty_pct,rpm
// ============================================================
#include <Arduino.h>
#include "pins.h"

// ---- wiring (شوف README)
// ⚠️ GPIO16/17 = PSRAM فـ ESP32-WROVER. إلا عندك WROVER → بدّلهم لـ 33 و 14.
const int FAN_PWM_PIN  = 16;   // → base ديال NPN عبر 1kΩ
const int FAN_TACH_PIN = 17;   // ← tach + pull-up 10kΩ لـ 3V3
const bool PWM_INVERTED = true; // NPN كيقلب الإشارة

const uint32_t PWM_FREQ = 25000;   // Intel 4-wire spec
const uint8_t  PWM_BITS = 8;
const int      PULSES_PER_REV = 2; // أغلب المراوح
const unsigned long REPORT_MS = 1000;
const unsigned long MIN_PULSE_US = 1000;  // فلتر noise (>30000 RPM = مستحيل)

volatile uint32_t pulseCount = 0;
volatile uint32_t lastPulseUs = 0;
int dutyPct = 50;
unsigned long lastReport = 0;

bool sweeping = false;
int sweepStep = 0;
unsigned long sweepNext = 0;
const unsigned long SWEEP_STEP_MS = 4000;
// true = sweep كيبدا بوحدو ملي يبوطي (مزيان مع serial_logger اللي كيشد الـ port)
const bool AUTO_SWEEP_ON_BOOT = false;

void IRAM_ATTR onTach() {
  uint32_t now = micros();
  if (now - lastPulseUs >= MIN_PULSE_US) {
    pulseCount++;
    lastPulseUs = now;
  }
}

void applyDuty(int pct) {
  dutyPct = constrain(pct, 0, 100);
  int out = PWM_INVERTED ? 100 - dutyPct : dutyPct;
  uint32_t raw = (uint32_t)out * ((1 << PWM_BITS) - 1) / 100;
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(FAN_PWM_PIN, raw);
#else
  ledcWrite(0, raw);
#endif
}

void handleSerial() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (cmd == "s") {
    sweeping = true;
    sweepStep = 0;
    sweepNext = millis();
    Serial.println("# sweep start");
  } else if (cmd.length() && isDigit(cmd[0])) {
    sweeping = false;
    applyDuty(cmd.toInt());
    Serial.printf("# duty=%d%%\n", dutyPct);
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(FAN_PWM_PIN, PWM_FREQ, PWM_BITS);
#else
  ledcSetup(0, PWM_FREQ, PWM_BITS);
  ledcAttachPin(FAN_PWM_PIN, 0);
#endif
  applyDuty(dutyPct);

  pinMode(FAN_TACH_PIN, INPUT);   // pull-up خارجي لـ 3V3
  attachInterrupt(digitalPinToInterrupt(FAN_TACH_PIN), onTach, FALLING);

  Serial.println("millis,duty_pct,rpm");
  if (AUTO_SWEEP_ON_BOOT) { sweeping = true; sweepNext = millis() + 3000; }
}

void loop() {
  handleSerial();

  if (sweeping && millis() >= sweepNext) {
    if (sweepStep > 10) {
      sweeping = false;
      Serial.println("# sweep done");
    } else {
      applyDuty(sweepStep * 10);
      sweepStep++;
      sweepNext = millis() + SWEEP_STEP_MS;
    }
  }

  if (millis() - lastReport >= REPORT_MS) {
    unsigned long elapsed = millis() - lastReport;
    lastReport = millis();
    noInterrupts();
    uint32_t pulses = pulseCount;
    pulseCount = 0;
    interrupts();
    uint32_t rpm = (uint64_t)pulses * 60000UL / (PULSES_PER_REV * elapsed);
    Serial.printf("%lu,%d,%lu\n", lastReport, dutyPct, (unsigned long)rpm);
  }
}
