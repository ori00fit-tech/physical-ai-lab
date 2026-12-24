// ============================================================
//  02-wireless-rf / 01 — NRF24 link quality (ping ↔ pong)
//
//  ping (ESP32 #A): كيصيفط packet كل 100ms، كيتسنى الرجوع ديالو،
//                   كيحسب loss / RTT / retries كل 100 packet،
//                   وكيصيفطهم للمنصة: lab/<NRF_DEVICE_ID>/telemetry
//  pong (ESP32 #B): كيرجع كل packet كيف ما جا. بلا Wi-Fi.
//
//  Offline-first: ping كيطبع CSV فـ Serial حتى بلا Wi-Fi/MQTT.
//  CSV: millis,sent,lost,loss_pct,rtt_avg_ms,rtt_max_ms,retries_avg,noack_pct
//
//  Serial (جوج الأجهزة — خاصهم نفس القيم!):
//    p0..p3   PA level (MIN/LOW/HIGH/MAX)   — فوق المكتب: p0
//    c0..c83  channel = 2400 + c MHz         — ghir 0..83 (ISM 2.4 GHz)
//    r        reset stats (ping)
// ============================================================
#include <Arduino.h>
#include <SPI.h>
#include <RF24.h>
#include "pins.h"

#if !defined(ROLE_PING) && !defined(ROLE_PONG)
  #error "عرّف ROLE_PING ولا ROLE_PONG (pio run -e ping / -e pong)"
#endif

#ifdef ROLE_PING
  #include <WiFi.h>
  #include <PubSubClient.h>
  #include <ArduinoJson.h>
  #if __has_include("secrets.h")
    #include "secrets.h"
  #else
    #warning "secrets.h missing -> using secrets.h.example (CI build only)"
    #include "secrets.h.example"
  #endif
  // هويّة MQTT خاصة بهاد اللوحة (باش ما تطيحش lab-node اللي عندو نفس DEVICE_ID)
  // فـ secrets.h:  #define NRF_DEVICE_ID "nrf-ping"  و  #define NRF_MQTT_PASSWORD "..."
  #ifndef NRF_DEVICE_ID
    #define NRF_DEVICE_ID DEVICE_ID
  #endif
  #ifndef NRF_MQTT_PASSWORD
    #define NRF_MQTT_PASSWORD MQTT_PASSWORD
  #endif
#endif

#ifndef NRF_SPI_HZ
  #define NRF_SPI_HZ 4000000
#endif

// ---------------- radio config (خاصها تكون نفس الشي فـ جوج)
const uint8_t  DEFAULT_CHANNEL = 76;        // 2476 MHz: فوق Wi-Fi ch 11، وسط ISM
const uint8_t  MAX_CHANNEL     = 83;        // 2483 MHz — آخر channel قانوني
const uint8_t  ADDR_TO_PONG[6] = "LABPI";
const uint8_t  ADDR_TO_PING[6] = "LABPO";

struct Packet {
  uint32_t seq;
  uint32_t sentUs;
};

RF24 radio(PIN_NRF_CE, PIN_NRF_CSN, NRF_SPI_HZ);
uint8_t channel = DEFAULT_CHANNEL;
uint8_t paLevel = RF24_PA_MIN;               // PA+LNA قريبين = تشبع → MIN

const char *PA_NAMES[] = {"MIN", "LOW", "HIGH", "MAX"};

bool radioSetup() {
  if (!radio.begin() || !radio.isChipConnected()) return false;
  radio.setPALevel(paLevel);
  radio.setDataRate(RF24_1MBPS);
  radio.setChannel(channel);
  radio.setPayloadSize(sizeof(Packet));
  radio.setRetries(5, 15);                   // 1.5ms × 15 محاولة
  radio.setAutoAck(true);
#ifdef ROLE_PING
  radio.openWritingPipe(ADDR_TO_PONG);
  radio.openReadingPipe(1, ADDR_TO_PING);
#else
  radio.openWritingPipe(ADDR_TO_PING);
  radio.openReadingPipe(1, ADDR_TO_PONG);
#endif
  radio.startListening();
  return true;
}

void resetStats();   // ping فقط

void handleSerial() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (cmd.length() >= 2 && cmd[0] == 'p') {
    int v = cmd.substring(1).toInt();
    if (v >= 0 && v <= 3) {
      paLevel = v;
      radio.setPALevel(paLevel);
      Serial.printf("# PA=%s\n", PA_NAMES[paLevel]);
    }
  } else if (cmd.length() >= 2 && cmd[0] == 'c') {
    int v = cmd.substring(1).toInt();
    if (v >= 0 && v <= MAX_CHANNEL) {
      channel = v;
      radio.setChannel(channel);
      Serial.printf("# channel=%u (%u MHz)\n", channel, 2400 + channel);
    } else {
      Serial.printf("# channel خاصو 0..%u\n", MAX_CHANNEL);
    }
  }
#ifdef ROLE_PING
  else if (cmd == "r") {
    resetStats();
    Serial.println("# stats reset");
  }
#endif
}

void haltWithError(const char *msg) {
  pinMode(PIN_LED_BUILTIN, OUTPUT);
  while (true) {
    Serial.println(msg);
    for (int i = 0; i < 6; i++) { digitalWrite(PIN_LED_BUILTIN, i % 2); delay(150); }
    delay(1000);
  }
}

// ============================================================ PONG
#ifdef ROLE_PONG
uint32_t echoed = 0, echoFail = 0;
unsigned long lastReport = 0;

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.setTimeout(50);   // readStringUntil ما يحبسش الـ loop
  delay(200);
  if (!radioSetup()) haltWithError("ERR: NRF24 ما جاوبش — شوف wiring / 3.3V / capacitor");
  Serial.printf("# pong ready · channel=%u · PA=%s\n", channel, PA_NAMES[paLevel]);
}

void loop() {
  handleSerial();
  if (radio.available()) {
    Packet p;
    radio.read(&p, sizeof(p));
    radio.stopListening();
    if (radio.write(&p, sizeof(p))) echoed++;
    else echoFail++;
    radio.startListening();
  }
  if (millis() - lastReport >= 5000) {
    lastReport = millis();
    Serial.printf("# echoed=%lu fail=%lu\n", (unsigned long)echoed, (unsigned long)echoFail);
  }
}
#endif

// ============================================================ PING
#ifdef ROLE_PING
const unsigned long PING_EVERY_MS    = 100;
const unsigned long REPLY_TIMEOUT_US = 20000;
const uint16_t      WINDOW           = 100;    // packets فـ كل نافذة (~10s)
const unsigned long MQTT_RETRY_MS    = 5000;

WiFiClient net;
PubSubClient mqtt(net);
char topicTelemetry[64], topicStatus[64];

uint32_t seq = 0;
uint16_t sent = 0, lost = 0, noAck = 0, received = 0;
uint32_t rttSumUs = 0, rttMaxUs = 0, retriesSum = 0;
unsigned long lastPing = 0, lastMqttTry = 0;

void resetStats() {
  sent = lost = noAck = received = 0;
  rttSumUs = rttMaxUs = retriesSum = 0;
}

void ensureMqtt() {
  if (WiFi.status() != WL_CONNECTED || mqtt.connected()) return;
  if (millis() - lastMqttTry < MQTT_RETRY_MS) return;
  lastMqttTry = millis();
  if (mqtt.connect(NRF_DEVICE_ID, NRF_DEVICE_ID, NRF_MQTT_PASSWORD, topicStatus, 1, true, "offline")) {
    mqtt.publish(topicStatus, "online", true);
    Serial.println("# MQTT connected");
  }
}

// packet واحد: صيفط، تسنى الرجوع، سجل النتيجة
void pingOnce() {
  Packet out = {++seq, micros()};
  radio.stopListening();
  bool acked = radio.write(&out, sizeof(out));
  retriesSum += radio.getARC();
  radio.startListening();
  sent++;
  if (!acked) { noAck++; lost++; return; }

  unsigned long start = micros();
  while (micros() - start < REPLY_TIMEOUT_US) {
    if (!radio.available()) continue;
    Packet in;
    radio.read(&in, sizeof(in));
    if (in.seq != out.seq) continue;          // رجوع قديم → نتجاهلوه
    uint32_t rtt = micros() - in.sentUs;
    rttSumUs += rtt;
    if (rtt > rttMaxUs) rttMaxUs = rtt;
    received++;
    return;
  }
  lost++;
}

void report() {
  float lossPct  = sent ? 100.0f * lost / sent : 0;
  float noAckPct = sent ? 100.0f * noAck / sent : 0;
  float rttAvgMs = received ? rttSumUs / 1000.0f / received : NAN;
  float rttMaxMs = rttMaxUs / 1000.0f;
  float retries  = sent ? (float)retriesSum / sent : 0;

  Serial.printf("%lu,%u,%u,%.1f,%.2f,%.2f,%.2f,%.1f\n", millis(), sent, lost, lossPct,
                rttAvgMs, rttMaxMs, retries, noAckPct);

  if (mqtt.connected()) {
    JsonDocument doc;
    doc["nrf_sent"]       = sent;
    doc["nrf_loss_pct"]   = lossPct;
    doc["nrf_noack_pct"]  = noAckPct;
    if (!isnan(rttAvgMs)) {
      doc["nrf_rtt_ms"]     = rttAvgMs;
      doc["nrf_rtt_max_ms"] = rttMaxMs;
    }
    doc["nrf_retries"]    = retries;
    doc["nrf_channel"]    = channel;
    doc["nrf_pa"]         = paLevel;
    doc["rssi"]           = WiFi.RSSI();
    char buf[256];
    serializeJson(doc, buf, sizeof(buf));
    mqtt.publish(topicTelemetry, buf);
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.setTimeout(50);   // readStringUntil ما يحبسش الـ loop
  delay(200);
  snprintf(topicTelemetry, sizeof(topicTelemetry), "lab/%s/telemetry", NRF_DEVICE_ID);
  snprintf(topicStatus,    sizeof(topicStatus),    "lab/%s/status",    NRF_DEVICE_ID);

  if (!radioSetup()) haltWithError("ERR: NRF24 ما جاوبش — شوف wiring / 3.3V / capacitor");

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);        // non-blocking
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(512);

  Serial.printf("# ping ready · channel=%u · PA=%s\n", channel, PA_NAMES[paLevel]);
  Serial.println("millis,sent,lost,loss_pct,rtt_avg_ms,rtt_max_ms,retries_avg,noack_pct");
}

void loop() {
  handleSerial();
  ensureMqtt();
  mqtt.loop();

  if (millis() - lastPing >= PING_EVERY_MS) {
    lastPing = millis();
    pingOnce();
    if (sent >= WINDOW) {
      report();
      resetStats();
    }
  }
}
#endif
