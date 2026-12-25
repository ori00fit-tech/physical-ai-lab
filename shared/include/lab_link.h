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
#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #warning "secrets.h missing -> using secrets.h.example (CI build only)"
  #include "secrets.h.example"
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
    net_.setTimeout(3);                        // connect ما يحبسش الـ loop بزاف (ثواني)
    mqtt_.setServer(MQTT_HOST, MQTT_PORT);
    mqtt_.setBufferSize(768);
    Serial.printf("# link: %s → %s:%d\n", id_, MQTT_HOST, MQTT_PORT);
  }

  void loop() {
    if (WiFi.status() == WL_CONNECTED && !mqtt_.connected() &&
        millis() - lastTry_ >= RETRY_MS) {
      lastTry_ = millis();
      if (mqtt_.connect(id_, id_, password_, topicStatus_, 1, true, "offline")) {
        mqtt_.publish(topicStatus_, "online", true);
        Serial.println("# MQTT connected");
      }
    }
    mqtt_.loop();
  }

  bool connected() { return mqtt_.connected(); }

  // كيرجع false إلا ما تصيفطش (offline ولا JSON كبير)
  bool publish(const JsonDocument &doc) {
    if (!mqtt_.connected()) return false;
    char buf[768];
    size_t n = serializeJson(doc, buf, sizeof(buf));
    if (n == 0 || n >= sizeof(buf)) return false;
    return mqtt_.publish(topicTelemetry_, buf);
  }

 private:
  static const unsigned long RETRY_MS = 5000;
  WiFiClient net_;
  PubSubClient mqtt_;
  const char *id_ = "";
  const char *password_ = "";
  char topicTelemetry_[64];
  char topicStatus_[64];
  unsigned long lastTry_ = 0;
};
