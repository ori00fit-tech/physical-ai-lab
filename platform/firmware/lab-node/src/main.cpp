// ============================================================
//  PHYSICAL AI LAB — Lab Node firmware  (platform v0.3)
//  DHT11 + PIR + OLED  →  MQTT (JSON)  +  Serial CSV
//
//  Offline-first: الحساسات و OLED و Serial كيخدمو حتى بلا Wi-Fi.
//  Wi-Fi/MQTT كيتعاودو بلا ما يوقفو loop (non-blocking).
//
//  Topics (DEVICE_ID = MQTT_USER):
//    lab/<id>/telemetry  JSON كل TELEMETRY_EVERY_MS
//    lab/<id>/event      JSON ملي كاين حركة (queue إلا MQTT مقطوع)
//    lab/<id>/status     "online" / "offline" (retained + LWT)
//
//  Phase 2 (WireGuard): إلا WG_PRIVATE_KEY معرّف فـ secrets.h،
//  الجهاز كيدير tunnel لـ VPS قبل MQTT. شوف platform/server/vps/wireguard.sh
// ============================================================
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <DHT.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <time.h>
#include <esp_system.h>
#include "pins.h"

#ifndef LAB_FW_VERSION
  #define LAB_FW_VERSION 701   // 0.7.1 (MAJOR*10000 + MINOR*100 + PATCH)
#endif

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #warning "secrets.h missing -> using secrets.h.example (CI build only)"
  #include "secrets.h.example"
#endif

#if defined(REQUIRE_WIREGUARD) && !defined(WG_PRIVATE_KEY)
  #error "env esp32dev-wireguard: زيد WG_* فـ secrets.h (sudo bash wireguard.sh add-peer <id> --esp32)"
#endif
#ifdef WG_PRIVATE_KEY
  #include <WireGuard-ESP32.h>
  #define USE_WIREGUARD 1
#else
  #define USE_WIREGUARD 0
#endif

// ---------------- config
const unsigned long TELEMETRY_EVERY_MS = 10000;
const unsigned long SENSOR_EVERY_MS    = 2000;
const unsigned long MQTT_RETRY_MS      = 5000;
const unsigned long MOTION_LED_MS      = 2000;
const unsigned long PIR_WARMUP_MS      = 30000;
const uint8_t       EVENT_QUEUE_LEN    = 16;   // motion events محفوظين ملي MQTT مقطوع

// ---------------- objects
DHT dht(PIN_DHT, DHT11);
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
WiFiClient net;
PubSubClient mqtt(net);

// Device health (نفس الأسماء ديال shared/include/lab_link.h)
bool wdtOn = false, wifiWasUp = false;
uint32_t wifiDisconnects = 0, mqttConnects = 0;
int bootReason = 0;

// ---------------- state
char topicTelemetry[64], topicEvent[64], topicStatus[64];
float tempC = NAN, humidity = NAN;
volatile bool motionFlag = false;
uint32_t motionCount = 0;
unsigned long lastSensor = 0, lastTelemetry = 0, lastMqttTry = 0, motionAt = 0;
bool oledOk = false, pirArmed = false, motionLed = false;

#if USE_WIREGUARD
WireGuard wg;
bool wgUp = false, ntpStarted = false;

// WireGuard خاصو الوقت الصحيح (handshake فيه timestamp) → NTP الأول
void ensureWireGuard() {
  if (wgUp || WiFi.status() != WL_CONNECTED) return;
  if (!ntpStarted) {
    configTime(0, 0, "pool.ntp.org", "time.google.com");
    ntpStarted = true;
    return;
  }
  if (time(nullptr) < 1700000000) return;   // مازال ما تزامنش
  IPAddress local;
  local.fromString(WG_LOCAL_IP);
  feedLoopWDT();                            // DNS ديال الـ endpoint يقدر يطول
  wgUp = wg.begin(local, WG_PRIVATE_KEY, WG_ENDPOINT, WG_PEER_PUBLIC, WG_ENDPOINT_PORT);
  Serial.println(wgUp ? "WireGuard up" : "ERR: WireGuard begin failed");
}
bool networkReady() { return WiFi.status() == WL_CONNECTED && wgUp; }
#else
bool networkReady() { return WiFi.status() == WL_CONNECTED; }
#endif

// Ring buffer: كل event = {count, age}. إلا تعمر، كنمسحو الأقدم.
struct PendingEvent { uint32_t count; unsigned long at; };
PendingEvent eventQueue[EVENT_QUEUE_LEN];
uint8_t qHead = 0, qLen = 0;
uint32_t eventsDropped = 0;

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
  oled.printf("W:%s%s M:%s\n",
              WiFi.status() == WL_CONNECTED ? "ok" : "--",
#if USE_WIREGUARD
              wgUp ? " V:ok" : " V:--",
#else
              "",
#endif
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
  if (!networkReady() || mqtt.connected()) return;
  if (millis() - lastMqttTry < MQTT_RETRY_MS) return;
  lastMqttTry = millis();
  feedLoopWDT();

  // LWT: إلا طاح الجهاز، broker كيكتب "offline" بوحدو
  if (mqtt.connect(DEVICE_ID, MQTT_USER, MQTT_PASSWORD, topicStatus, 1, true, "offline")) {
    mqttConnects++;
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
  doc["min_free_heap"] = ESP.getMinFreeHeap();
  doc["wifi_disconnects"] = wifiDisconnects;
  doc["mqtt_connects"] = mqttConnects;
  doc["boot_reason"]  = bootReason;
  doc["fw_version"]   = LAB_FW_VERSION;
  char buf[512];
  serializeJson(doc, buf, sizeof(buf));
  mqtt.publish(topicTelemetry, buf);
}

void queueMotion(unsigned long now) {
  if (qLen == EVENT_QUEUE_LEN) {          // ممتلئ → نخسرو الأقدم
    qHead = (qHead + 1) % EVENT_QUEUE_LEN;
    qLen--;
    eventsDropped++;
  }
  eventQueue[(qHead + qLen) % EVENT_QUEUE_LEN] = {motionCount, now};
  qLen++;
}

// كيصيفط events اللي تسناو (بالترتيب). age_ms = شحال تعطل قبل ما يتصيفط.
void flushEvents() {
  while (qLen && mqtt.connected()) {
    const PendingEvent &e = eventQueue[qHead];
    JsonDocument doc;
    doc["type"]   = "motion";
    doc["count"]  = e.count;
    doc["age_ms"] = millis() - e.at;
    if (eventsDropped) doc["dropped"] = eventsDropped;
    char buf[128];
    serializeJson(doc, buf, sizeof(buf));
    if (!mqtt.publish(topicEvent, buf)) return;   // نعاودو من بعد
    qHead = (qHead + 1) % EVENT_QUEUE_LEN;
    qLen--;
  }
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

  // connect كامل (TCP + CONNACK) ≤ 4 s < watchdog (5 s)
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  net.setConnectionTimeout(2000);       // ms
#else
  net.setTimeout(2);                    // core 2.x (env WireGuard): ثواني
#endif
  mqtt.setSocketTimeout(2);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(512);

  bootReason = (int)esp_reset_reason();
  Serial.printf("# fw %d · boot_reason %d%s\n", LAB_FW_VERSION, bootReason,
                bootReason == ESP_RST_BROWNOUT ? " (BROWNOUT: التغذية ضعيفة!)" :
                bootReason == ESP_RST_TASK_WDT ? " (WATCHDOG: الـ loop علق)" :
                bootReason == ESP_RST_PANIC    ? " (PANIC: crash)" : "");

  Serial.println("millis,temp_c,humidity,motion_count");   // CSV header
}

void loop() {
  unsigned long now = millis();
  if (!wdtOn) { enableLoopWDT(); wdtOn = true; }   // loop علق > 5 s → reboot (boot_reason 6)
  bool up = WiFi.status() == WL_CONNECTED;
  if (wifiWasUp && !up) { wifiDisconnects++; Serial.println("ERR: Wi-Fi lost"); }
  wifiWasUp = up;

  // PIR كيتسلح بعد warm-up بلا ما نبلوكيو setup
  if (!pirArmed && now >= PIR_WARMUP_MS) {
    attachInterrupt(digitalPinToInterrupt(PIN_PIR), onMotion, RISING);
    pirArmed = true;
    Serial.println("PIR armed");
  }

  if (motionFlag) {
    motionFlag = false;
    motionCount++;
    motionAt = now;
    motionLed = true;
    queueMotion(now);
  }
  // subtraction = صحيح حتى بعد millis() overflow (~49 يوم)
  if (motionLed && now - motionAt >= MOTION_LED_MS) motionLed = false;
  digitalWrite(PIN_LED_BUILTIN, motionLed);

  if (now - lastSensor >= SENSOR_EVERY_MS) {
    lastSensor = now;
    readSensors();
    printCsv();
    drawOled();
  }

#if USE_WIREGUARD
  ensureWireGuard();
#endif
  ensureMqtt();
  mqtt.loop();
  flushEvents();

  if (now - lastTelemetry >= TELEMETRY_EVERY_MS) {
    lastTelemetry = now;
    publishTelemetry();
  }
}
