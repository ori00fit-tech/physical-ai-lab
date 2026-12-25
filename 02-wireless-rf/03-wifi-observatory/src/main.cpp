// ============================================================
//  02-wireless-rf / 03 — Wi-Fi Observatory (2.4 GHz، أرقام مجمعة ghir)
//
//  كل 30s: passive scan (كنسمعو الـ beacons، ما كنصيفطو والو)، ومن بعد:
//    - شحال من شبكة فـ كل channel (1..13)
//    - قوة الـ router ديالنا (RSSI) والـ channel ديالو
//    - شحال من شبكة كتداخل معانا، وأقوى وحدة فيهم (رقم ghir)
//    - أحسن channel (1 / 6 / 11) حسب التداخل
//  → Serial (histogram) + lab/<WIFI_OBS_DEVICE_ID>/telemetry
//
//  🔒 الخصوصية (SAFETY.md): ما كنسجلو حتى SSID ولا MAC ديال الناس.
//     كنحسبو أرقام فـ الذاكرة، كنصيفطو المجاميع ghir، وكنمسحو النتائج (scanDelete).
// ============================================================
#include <Arduino.h>
#include <WiFi.h>          // LDF ما كيقراش shared/include → نذكروها هنا
#include "pins.h"
#include "lab_link.h"

#ifndef WIFI_OBS_DEVICE_ID
  #define WIFI_OBS_DEVICE_ID DEVICE_ID
#endif
#ifndef WIFI_OBS_PASSWORD
  #define WIFI_OBS_PASSWORD MQTT_PASSWORD
#endif

const unsigned long SCAN_EVERY_MS     = 30000;
const unsigned long OFFLINE_SCAN_MS   = 20000;  // بلا Wi-Fi: نبداو نقيسو بعد 20s
const uint32_t      MS_PER_CHANNEL    = 120;    // passive: 13 × 120ms ≈ 1.6s
const int           CHANNELS          = 13;
const int           OVERLAP           = 5;      // 20 MHz ≈ 4 channels + 1 → |Δch| < 5 كيتداخلو

LabLink lab;
unsigned long lastScan = 0;
bool firstScanDone = false;

struct Stats {
  int   count[CHANNELS + 1] = {0};   // [1..13]
  float powerMw[CHANNELS + 1] = {0}; // مجموع القوة (mW) فـ كل channel
  int   neighbors = 0;
  int   overlap = 0;
  int   strongestOverlap = -127;     // dBm
};

float dbmToMw(int dbm) { return powf(10.0f, dbm / 10.0f); }

// كمية التداخل اللي كيحس بيها channel c من كل الجيران
float interference(const Stats &s, int c) {
  float score = 0;
  for (int ch = 1; ch <= CHANNELS; ch++) {
    int d = abs(ch - c);
    if (d < OVERLAP) score += s.powerMw[ch] * (1.0f - (float)d / OVERLAP);
  }
  return score;
}

void scanOnce() {
  bool online = WiFi.status() == WL_CONNECTED;
  int ownCh = online ? WiFi.channel() : 0;
  uint8_t ownBssid[6] = {0};
  if (online) memcpy(ownBssid, WiFi.BSSID(), 6);   // فـ الذاكرة ghir، باش ما نحسبوش راسنا

  int n = WiFi.scanNetworks(false, true, true, MS_PER_CHANNEL);   // sync, hidden, passive
  if (n < 0) {
    Serial.printf("# scan failed (%d)\n", n);
    return;
  }

  Stats s;
  for (int i = 0; i < n; i++) {
    int ch = WiFi.channel(i);
    int rssi = WiFi.RSSI(i);
    if (ch < 1 || ch > CHANNELS) continue;
    if (online && memcmp(WiFi.BSSID(i), ownBssid, 6) == 0) continue;   // الـ router ديالنا
    s.count[ch]++;
    s.powerMw[ch] += dbmToMw(rssi);
    s.neighbors++;
    if (ownCh && abs(ch - ownCh) < OVERLAP) {
      s.overlap++;
      if (rssi > s.strongestOverlap) s.strongestOverlap = rssi;
    }
  }
  WiFi.scanDelete();   // نمسحو كلشي (SSID/BSSID) من الذاكرة

  const int candidates[] = {1, 6, 11};
  int best = 1;
  for (int c : candidates)
    if (interference(s, c) < interference(s, best)) best = c;

  // ---------- Serial: histogram
  int ownRssi = online ? WiFi.RSSI() : 0;
  Serial.printf("\n# scan: %d جيران · router: ch %d، %d dBm · ⭐ أحسن: ch %d\n",
                s.neighbors, ownCh, ownRssi, best);
  for (int ch = 1; ch <= CHANNELS; ch++) {
    Serial.printf("ch %2d %2d |", ch, s.count[ch]);
    for (int k = 0; k < s.count[ch] && k < 30; k++) Serial.print("█");
    if (ch == ownCh) Serial.print("  ← router ديالنا");
    if (ch == best)  Serial.print("  ⭐");
    Serial.println();
  }

  // ---------- المنصة (أرقام ghir)
  JsonDocument doc;
  doc["wifi_ap_count"]   = s.neighbors;
  doc["wifi_best_ch"]    = best;
  if (online) {
    doc["wifi_rssi_dbm"]    = ownRssi;
    doc["wifi_own_ch"]      = ownCh;
    doc["wifi_overlap_aps"] = s.overlap;
    if (s.overlap) doc["wifi_strongest_dbm"] = s.strongestOverlap;
  }
  for (int ch = 1; ch <= CHANNELS; ch++) {
    char key[20];
    snprintf(key, sizeof(key), "wifi_ch%02d_aps", ch);
    doc[key] = s.count[ch];
  }
  lab.publish(doc);
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(200);
  lab.begin(WIFI_OBS_DEVICE_ID, WIFI_OBS_PASSWORD);
  Serial.println("# Wi-Fi observatory · passive scan كل 30s · بلا SSID/MAC");
}

void loop() {
  lab.loop();
  bool online = WiFi.status() == WL_CONNECTED;
  // scan وسط الاتصال كيخسر الـ connect → نتسناو Wi-Fi، ولا 20s (offline mode)
  if (!firstScanDone && !online && millis() < OFFLINE_SCAN_MS) return;
  if (firstScanDone && millis() - lastScan < SCAN_EVERY_MS) return;
  lastScan = millis();
  firstScanDone = true;
  scanOnce();
}
