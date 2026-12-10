// ============================================================
//  PHYSICAL AI LAB — Lab Node firmware  (platform v0.3)
//  DHT11 + PIR + OLED  →  MQTT (JSON)  +  Serial CSV
//
//  Offline-first: الحساسات و OLED و Serial كيخدمو حتى بلا Wi-Fi.
//  Wi-Fi/MQTT كيتعاودو بلا ما يوقفو loop (non-blocking).
//
//  Topics (DEVICE_ID = MQTT_USER):
//    lab/<id>/telemetry  JSON كل TELEMETRY_EVERY_MS
//    lab/<id>/event      JSON ملي كاين حركة
//    lab/<id>/status     "online" / "offline" (retained + LWT)
// ============================================================
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <DHT.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "pins.h"

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #warning "secrets.h missing -> using secrets.h.example (CI build only)"
  #include "secrets.h.example"
#endif

// ---------------- config
const unsigned long TELEMETRY_EVERY_MS = 10000;
const unsigned long SENSOR_EVERY_MS    = 2000;
const unsigned long MQTT_RETRY_MS      = 5000;
const unsigned long MOTION_LED_MS      = 2000;
const unsigned long PIR_WARMUP_MS      = 30000;

// ---------------- objects
DHT dht(PIN_DHT, DHT11);
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
WiFiClient net;
PubSubClient mqtt(net);

// ---------------- state
char topicTelemetry[64], topicEvent[64], topicStatus[64];
float tempC = NAN, humidity = NAN;
volatile bool motionFlag = false;
uint32_t motionCount = 0;
unsigned long lastSensor = 0, lastTelemetry = 0, lastMqttTry = 0, motionUntil = 0;
bool oledOk = false, pirArmed = false;

void IRAM_ATTR onMotion() { motionFlag = true; }

// ---------------- helpers
void readSensors() {
  float h = dht.readHumidity();
  float t = dht.readTemperature();
  if (!isnan(h) && !isnan(t)) { humidity = h; tempC = t; }
  else Serial.println("ERR: DHT read failed");
}

void printCsv() {   // نفس format اللي كيفهمو tools/serial_logger.py
  Serial.printf("%lu,%.1f,%.1f,%u\n", millis(), tempC, humidity, motionCount);
}

void drawOled() {
  if (!oledOk) return;
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.printf("%s\n", DEVICE_ID);
  oled.printf("W:%s M:%s\n",
              WiFi.status() == WL_CONNECTED ? "ok" : "--",
              mqtt.connected() ? "ok" : "--");
  oled.setTextSize(2);
  oled.setCursor(0, 22);
  if (isnan(tempC)) oled.println("--.- C");
  else              oled.printf("%.1f C\n", tempC);
  if (isnan(humidity)) oled.print("-- %");
  else                 oled.printf("%.0f %%", humidity);
  oled.setTextSize(1);
  oled.setCursor(90, 56);
  oled.printf("mv:%u", motionCount);
  oled.display();
}

void ensureMqtt() {
  if (WiFi.status() != WL_CONNECTED || mqtt.connected()) return;
  if (millis() - lastMqttTry < MQTT_RETRY_MS) return;
  lastMqttTry = millis();

  // LWT: إلا طاح الجهاز، broker كيكتب "offline" بوحدو
  if (mqtt.connect(DEVICE_ID, MQTT_USER, MQTT_PASSWORD, topicStatus, 1, true, "offline")) {
    mqtt.publish(topicStatus, "online", true);
    Serial.println("MQTT connected");
  } else {
    Serial.printf("ERR: MQTT connect failed rc=%d\n", mqtt.state());
  }
}

void publishTelemetry() {
  if (!mqtt.connected()) return;
  JsonDocument doc;
  if (!isnan(tempC))    doc["temp_c"]   = tempC;
  if (!isnan(humidity)) doc["humidity"] = humidity;
  doc["motion_count"] = motionCount;
  doc["rssi"]         = WiFi.RSSI();
  doc["uptime_s"]     = millis() / 1000;
  doc["free_heap"]    = ESP.getFreeHeap();
  char buf[256];
  serializeJson(doc, buf, sizeof(buf));
  mqtt.publish(topicTelemetry, buf);
}

void publishMotion() {
  if (!mqtt.connected()) return;
  JsonDocument doc;
  doc["type"]  = "motion";
  doc["count"] = motionCount;
  char buf[96];
  serializeJson(doc, buf, sizeof(buf));
  mqtt.publish(topicEvent, buf);
}

// ---------------- setup / loop
void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(PIN_LED_BUILTIN, OUTPUT);
  pinMode(PIN_PIR, INPUT);

  snprintf(topicTelemetry, sizeof(topicTelemetry), "lab/%s/telemetry", DEVICE_ID);
  snprintf(topicEvent,     sizeof(topicEvent),     "lab/%s/event",     DEVICE_ID);
  snprintf(topicStatus,    sizeof(topicStatus),    "lab/%s/status",    DEVICE_ID);

  dht.begin();
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, OLED_I2C_ADDR);
  if (oledOk) oled.setTextColor(SSD1306_WHITE);
  else Serial.println("ERR: OLED not found");

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);   // non-blocking

  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(512);

  Serial.println("millis,temp_c,humidity,motion_count");   // CSV header
}

void loop() {
  unsigned long now = millis();

  // PIR كيتسلح بعد warm-up بلا ما نبلوكيو setup
  if (!pirArmed && now > PIR_WARMUP_MS) {
    attachInterrupt(digitalPinToInterrupt(PIN_PIR), onMotion, RISING);
    pirArmed = true;
    Serial.println("PIR armed");
  }

  if (motionFlag) {
    motionFlag = false;
    motionCount++;
    motionUntil = now + MOTION_LED_MS;
    publishMotion();
  }
  digitalWrite(PIN_LED_BUILTIN, now < motionUntil);

  if (now - lastSensor >= SENSOR_EVERY_MS) {
    lastSensor = now;
    readSensors();
    printCsv();
    drawOled();
  }

  ensureMqtt();
  mqtt.loop();

  if (now - lastTelemetry >= TELEMETRY_EVERY_MS) {
    lastTelemetry = now;
    publishTelemetry();
  }
}
