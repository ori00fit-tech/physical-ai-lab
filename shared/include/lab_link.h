// lab_link.h — Wi-Fi + MQTT مشترك لمشاريع Wireless Observatory.
//
// كل جهاز كيصيفط لـ lab/<id>/telemetry (JSON: metric → رقم)، ونفس المنصة كتخزن وتعرض.
// Offline-first: إلا ما كانش Wi-Fi ولا MQTT، الكود ديالك كيكمل عادي (Serial).
//
//   #include <WiFi.h>      // LDF ما كيقراش shared/include → ذكرها فـ src
//   #include "lab_link.h"
//   LabLink lab;     (ماشي "link": كاينة function بهاد السمية فـ POSIX)
//   lab.begin(CC_DEVICE_ID, CC_MQTT_PASSWORD);   // فـ setup()
//   lab.loop();                                    // فـ loop()
//   JsonDocument doc; doc["x"] = 1; lab.publish(doc);
//
// كل جهاز = هوية MQTT خاصة بيه: ./add-device.sh <id>  (ACL: lab/<id>/# ghir)
//
// Device health (v0.7.1): publish() كيزيد بوحدو هاد الـ metrics لكل رسالة
// (إلا ما كانوش ديجا فـ doc). شوف docs/DATA-QUALITY.md للوحدات و boot_reason.
//   uptime_s · free_heap · min_free_heap · rssi · wifi_disconnects · mqtt_connects
//   boot_reason (esp_reset_reason: 1 power-on · 4 panic · 6 task WDT · 9 brownout …)
//   fw_version  (MAJOR*10000 + MINOR*100 + PATCH → 0.7.1 = 701)
// Watchdog: من أول loop()، إلا علق الـ loop > 5 s → reboot و boot_reason = 6.
#pragma once
#include <Arduino.h>
#include <esp_system.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #warning "secrets.h missing -> using secrets.h.example (CI build only)"
  #include "secrets.h.example"
#endif

#ifndef LAB_FW_VERSION
  #define LAB_FW_VERSION 701   // 0.7.1
#endif

class LabLink {
 public:
  LabLink() : mqtt_(net_) {}

  // id و password خاصهم يعيشو طول البرنامج (string literals من secrets.h)
  void begin(const char *id, const char *password) {
    id_ = id;
    password_ = password;
    snprintf(topicTelemetry_, sizeof(topicTelemetry_), "lab/%s/telemetry", id_);
    snprintf(topicStatus_, sizeof(topicStatus_), "lab/%s/status", id_);
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);     // non-blocking
    // connect كامل (TCP + CONNACK) ≤ 4 s < watchdog (5 s)
    net_.setConnectionTimeout(2000);           // ms
    mqtt_.setSocketTimeout(2);                 // s (default 15 → كان يطيح الـ watchdog)
    mqtt_.setServer(MQTT_HOST, MQTT_PORT);
    mqtt_.setBufferSize(BUF);
    bootReason_ = (int)esp_reset_reason();
    Serial.printf("# link: %s → %s:%d · fw %d · boot_reason %d%s\n", id_, MQTT_HOST, MQTT_PORT,
                  LAB_FW_VERSION, bootReason_,
                  bootReason_ == ESP_RST_BROWNOUT ? " (BROWNOUT: التغذية ضعيفة!)" :
                  bootReason_ == ESP_RST_TASK_WDT ? " (WATCHDOG: الـ loop علق)" :
                  bootReason_ == ESP_RST_PANIC    ? " (PANIC: crash)" : "");
  }

  void loop() {
    if (!wdtOn_) {                 // من بعد setup(): الأخطاء ديال setup كيبقاو ظاهرين
      enableLoopWDT();             // Arduino core كيغذيه بعد كل loop()
      wdtOn_ = true;
    }
    bool up = WiFi.status() == WL_CONNECTED;
    if (wifiWasUp_ && !up) {
      wifiDisconnects_++;
      Serial.println("# Wi-Fi lost");
    }
    wifiWasUp_ = up;
    if (up && !mqtt_.connected() && millis() - lastTry_ >= RETRY_MS) {
      lastTry_ = millis();
      feedLoopWDT();
      if (mqtt_.connect(id_, id_, password_, topicStatus_, 1, true, "offline")) {
        mqttConnects_++;
        mqtt_.publish(topicStatus_, "online", true);
        Serial.println("# MQTT connected");
      }
    }
    mqtt_.loop();
  }

  bool connected() { return mqtt_.connected(); }

  // كيرجع false إلا ما تصيفطش (offline ولا JSON كبير). كيزيد health metrics لـ doc.
  bool publish(JsonDocument &doc) {
    if (!mqtt_.connected()) return false;
    addHealth(doc);
    char buf[BUF];
    size_t n = serializeJson(doc, buf, sizeof(buf));
    if (n == 0 || n >= sizeof(buf)) return false;
    return mqtt_.publish(topicTelemetry_, buf);
  }

 private:
  template <typename T>
  static void put(JsonDocument &doc, const char *k, T v) {
    if (doc[k].isNull()) doc[k] = v;
  }
  void addHealth(JsonDocument &doc) {
    put(doc, "uptime_s", millis() / 1000);
    put(doc, "free_heap", ESP.getFreeHeap());
    put(doc, "min_free_heap", ESP.getMinFreeHeap());
    put(doc, "rssi", WiFi.RSSI());
    put(doc, "wifi_disconnects", wifiDisconnects_);
    put(doc, "mqtt_connects", mqttConnects_);
    put(doc, "boot_reason", bootReason_);
    put(doc, "fw_version", LAB_FW_VERSION);
  }

  static const unsigned long RETRY_MS = 5000;
  static const size_t BUF = 1024;
  WiFiClient net_;
  PubSubClient mqtt_;
  const char *id_ = "";
  const char *password_ = "";
  char topicTelemetry_[64];
  char topicStatus_[64];
  unsigned long lastTry_ = 0;
  bool wdtOn_ = false;
  bool wifiWasUp_ = false;
  uint32_t wifiDisconnects_ = 0;
  uint32_t mqttConnects_ = 0;
  int bootReason_ = 0;
};
