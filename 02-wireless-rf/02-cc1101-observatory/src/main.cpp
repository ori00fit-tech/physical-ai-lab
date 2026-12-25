// ============================================================
//  02-wireless-rf / 02 — CC1101 433 MHz observatory (beacon → observer)
//
//  beacon   (ESP32 #A): كيصيفط packet صغير ديالنا كل 500ms. بلا Wi-Fi.
//  observer (ESP32 #B): كيستقبل، وكل 10s كيحسب:
//      loss (من الأرقام ديال seq)، RSSI (قوة الإشارة)، LQI (جودة)،
//      noise floor (الضجيج ملي ما كاين حتى packet)، و SNR = RSSI − noise
//    → CSV فـ Serial + lab/<CC_DEVICE_ID>/telemetry
//
//  CSV: millis,rx,lost,loss_pct,rssi_avg,rssi_min,lqi_avg,noise_dbm,snr_db
//
//  ⚖️ القانون (SAFETY.md):
//   - الإرسال ghir بين أجهزتنا، فـ 433.05–434.79 MHz (ISM / SRD)، قوة صغيرة.
//   - packet كل 500ms (~20ms فـ الهوا) ≈ 4% duty cycle (< 10%).
//   - الـ observer كيتجاهل أي packet ماشي ديالنا (sync word + magic)، وما كيسجلش محتواه.
//   - Band scan (أمر s) = قياس الطاقة ghir (RSSI)، بلا فك حتى إشارة.
//
//  Serial (جوج الأجهزة — خاصهم نفس f):
//    f433.92     frequency (MHz) — ghir 433.10..434.74
//    p0          beacon: قوة الإرسال dBm (-30, -20, -10, 0, 5, 7, 10)
//    s           observer: band scan (433.1→434.7 MHz) + رسم فـ Serial
// ============================================================
#include <Arduino.h>
#include <ELECHOUSE_CC1101_SRC_DRV.h>
#include "pins.h"

#if !defined(ROLE_BEACON) && !defined(ROLE_OBSERVER)
  #error "عرّف ROLE_BEACON ولا ROLE_OBSERVER (pio run -e beacon / -e observer)"
#endif

#ifdef ROLE_OBSERVER
  #include <WiFi.h>        // LDF ما كيقراش shared/include → نذكروها هنا
  #include "lab_link.h"
  #ifndef CC_DEVICE_ID
    #define CC_DEVICE_ID DEVICE_ID
  #endif
  #ifndef CC_MQTT_PASSWORD
    #define CC_MQTT_PASSWORD MQTT_PASSWORD
  #endif
#endif

// ---------------- radio (خاصو يكون نفس الشي فـ جوج)
const float    BAND_MIN_MHZ    = 433.10;   // 433.05 + هامش ديال الإشارة
const float    BAND_MAX_MHZ    = 434.74;   // 434.79 − هامش
const float    DEFAULT_MHZ     = 433.92;
const uint8_t  MAGIC[4]        = {'L', 'A', 'B', '1'};
const unsigned long BEACON_EVERY_MS = 500;

struct __attribute__((packed)) Packet {
  uint8_t  magic[4];
  uint32_t seq;
  int8_t   txPowerDbm;
};

float freqMhz = DEFAULT_MHZ;
int   txPowerDbm = 0;                       // 1 mW
const int ALLOWED_PA[] = {-30, -20, -10, 0, 5, 7, 10};

bool radioSetup() {
  ELECHOUSE_cc1101.setSpiPin(PIN_SPI_SCK, PIN_SPI_MISO, PIN_SPI_MOSI, PIN_CC_CSN);
  ELECHOUSE_cc1101.setGDO0(PIN_CC_GDO0);
  // VERSION register: 0x14 ولا 0x04. 0x00 / 0xFF = ما كاين حتى chip (MISO خاوي)
  ELECHOUSE_cc1101.getCC1101();                     // كيوجد SPI
  byte version = ELECHOUSE_cc1101.SpiReadStatus(0x31);
  Serial.printf("# CC1101 version 0x%02X\n", version);
  if (version == 0x00 || version == 0xFF) return false;
  ELECHOUSE_cc1101.Init();
  ELECHOUSE_cc1101.setCCMode(1);            // packet mode
  ELECHOUSE_cc1101.setModulation(0);        // 2-FSK
  ELECHOUSE_cc1101.setMHZ(freqMhz);
  ELECHOUSE_cc1101.setDeviation(25.39);     // kHz
  ELECHOUSE_cc1101.setDRate(9.6);           // kbps
  ELECHOUSE_cc1101.setRxBW(101.56);         // ≥ 2×deviation + data rate
  ELECHOUSE_cc1101.setPA(txPowerDbm);
  ELECHOUSE_cc1101.setSyncMode(2);          // 16/16 sync bits
  ELECHOUSE_cc1101.setSyncWord(0x4C, 0x42); // "LB": كيفلتر أغلب الإشارات الأخرى
  ELECHOUSE_cc1101.setPktFormat(0);
  ELECHOUSE_cc1101.setLengthConfig(1);      // variable length
  ELECHOUSE_cc1101.setPacketLength(sizeof(Packet));   // أطول من هادا → الـ chip كيرميه
  ELECHOUSE_cc1101.setCrc(1);
  ELECHOUSE_cc1101.setAdrChk(0);
  return true;
}

bool freqAllowed(float f) { return f >= BAND_MIN_MHZ && f <= BAND_MAX_MHZ; }

void haltWithError(const char *msg) {
  pinMode(PIN_LED_BUILTIN, OUTPUT);
  while (true) {
    Serial.println(msg);
    for (int i = 0; i < 6; i++) { digitalWrite(PIN_LED_BUILTIN, i % 2); delay(150); }
    delay(1000);
  }
}

// كيرجع true إلا الأمر تعالج هنا
bool handleCommonCommand(const String &cmd) {
  if (cmd.length() >= 2 && cmd[0] == 'f') {
    float f = cmd.substring(1).toFloat();
    if (!freqAllowed(f)) {
      Serial.printf("# f خاصها %.2f..%.2f MHz\n", BAND_MIN_MHZ, BAND_MAX_MHZ);
      return true;
    }
    freqMhz = f;
    ELECHOUSE_cc1101.setMHZ(freqMhz);
#ifdef ROLE_OBSERVER
    ELECHOUSE_cc1101.SetRx();
#endif
    Serial.printf("# freq=%.2f MHz\n", freqMhz);
    return true;
  }
  return false;
}

// ============================================================ BEACON
#ifdef ROLE_BEACON
uint32_t seq = 0;
unsigned long lastTx = 0;

void handleSerial() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (handleCommonCommand(cmd)) return;
  if (cmd.length() >= 2 && cmd[0] == 'p') {
    int v = cmd.substring(1).toInt();
    for (int a : ALLOWED_PA) {
      if (a == v) {
        txPowerDbm = v;
        ELECHOUSE_cc1101.setPA(txPowerDbm);
        Serial.printf("# PA=%d dBm\n", txPowerDbm);
        return;
      }
    }
    Serial.println("# PA: -30 -20 -10 0 5 7 10");
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.setTimeout(50);
  delay(200);
  if (!radioSetup()) haltWithError("ERR: CC1101 ما جاوبش — شوف wiring / 3.3V");
  Serial.printf("# beacon ready · %.2f MHz · %d dBm · كل %lu ms\n",
                freqMhz, txPowerDbm, BEACON_EVERY_MS);
}

void loop() {
  handleSerial();
  if (millis() - lastTx < BEACON_EVERY_MS) return;
  lastTx = millis();
  Packet p;
  memcpy(p.magic, MAGIC, 4);
  p.seq = ++seq;
  p.txPowerDbm = txPowerDbm;
  ELECHOUSE_cc1101.SendData((byte *)&p, sizeof(p));
  digitalWrite(PIN_LED_BUILTIN, seq % 2);
  if (seq % 20 == 0) Serial.printf("# sent %lu\n", (unsigned long)seq);
}
#endif

// ============================================================ OBSERVER
#ifdef ROLE_OBSERVER
const unsigned long WINDOW_MS       = 10000;
const unsigned long NOISE_EVERY_MS  = 50;
const uint32_t      MAX_GAP         = 1000;   // أكبر = beacon تعاود تشعل
const int           MAX_NOISE       = 200;

LabLink lab;

uint32_t lastSeq = 0;
bool     haveLast = false;
uint16_t rx = 0, lost = 0;
long     rssiSum = 0, lqiSum = 0;
int      rssiMin = 0;
int8_t   lastTxPower = 0;
int      noise[MAX_NOISE];
int      noiseN = 0;
unsigned long windowStart = 0, lastNoise = 0, lastPacketAt = 0;

void resetWindow() {
  rx = lost = 0;
  rssiSum = lqiSum = 0;
  rssiMin = 0;
  noiseN = 0;
  windowStart = millis();
}

int medianNoise() {
  if (noiseN == 0) return 0;
  int tmp[MAX_NOISE];
  memcpy(tmp, noise, noiseN * sizeof(int));
  for (int i = 1; i < noiseN; i++) {            // insertion sort
    int v = tmp[i], j = i - 1;
    while (j >= 0 && tmp[j] > v) { tmp[j + 1] = tmp[j]; j--; }
    tmp[j + 1] = v;
  }
  return tmp[noiseN / 2];
}

void onPacket() {
  // RSSI و LQI ديال هاد الـ packet: نقراوهم **قبل** ReceiveData (اللي كيرجع لـ RX)
  int rssi = ELECHOUSE_cc1101.getRssi();
  int lqi  = ELECHOUSE_cc1101.getLqi() & 0x7F;   // bit 7 = CRC OK
  byte buf[64];
  int len = ELECHOUSE_cc1101.ReceiveData(buf);
  // ماشي ديالنا → نتجاهلوه كامل (ما كنسجلوش والو منو)
  if (len != (int)sizeof(Packet) || memcmp(buf, MAGIC, 4) != 0) return;

  Packet p;
  memcpy(&p, buf, sizeof(p));
  if (haveLast && p.seq > lastSeq && p.seq - lastSeq <= MAX_GAP) {
    lost += p.seq - lastSeq - 1;
  }
  lastSeq = p.seq;
  haveLast = true;
  lastTxPower = p.txPowerDbm;
  lastPacketAt = millis();

  rx++;
  rssiSum += rssi;
  lqiSum  += lqi;
  if (rx == 1 || rssi < rssiMin) rssiMin = rssi;
}

// الضجيج: RSSI ملي ما كاين حتى packet (بعيد على آخر packet بـ 30ms)
void sampleNoise() {
  if (millis() - lastNoise < NOISE_EVERY_MS) return;
  lastNoise = millis();
  if (millis() - lastPacketAt < 30 || noiseN >= MAX_NOISE) return;
  noise[noiseN++] = ELECHOUSE_cc1101.getRssi();
}

void report() {
  const uint16_t expected = WINDOW_MS / BEACON_EVERY_MS;
  if (rx == 0) {            // والو: الرابط مقطوع
    lost = expected;
    haveLast = false;       // الفراغ تحسب هنا، ما نعاودوش نحسبوه من seq
  }
  uint16_t total = rx + lost;
  float lossPct  = total ? 100.0f * lost / total : 0;
  int   noiseDbm = medianNoise();

  if (rx) {
    float rssiAvg = (float)rssiSum / rx;
    float lqiAvg  = (float)lqiSum / rx;
    float snr     = noiseN ? rssiAvg - noiseDbm : NAN;
    Serial.printf("%lu,%u,%u,%.1f,%.1f,%d,%.1f,%d,%.1f\n", millis(), rx, lost, lossPct,
                  rssiAvg, rssiMin, lqiAvg, noiseDbm, snr);
    JsonDocument doc;
    doc["cc_rx"]          = rx;
    doc["cc_lost"]        = lost;
    doc["cc_loss_pct"]    = lossPct;
    doc["cc_rssi_dbm"]    = rssiAvg;
    doc["cc_rssi_min_dbm"] = rssiMin;
    doc["cc_lqi"]         = lqiAvg;
    if (noiseN) {
      doc["cc_noise_dbm"] = noiseDbm;
      doc["cc_snr_db"]    = snr;
    }
    doc["cc_freq_mhz"]    = freqMhz;
    doc["cc_tx_pa_dbm"]   = lastTxPower;
    doc["rssi"]           = WiFi.RSSI();
    lab.publish(doc);
  } else {
    Serial.printf("%lu,0,%u,100.0,,,,%d,\n", millis(), lost, noiseDbm);
    JsonDocument doc;
    doc["cc_rx"]       = 0;
    doc["cc_lost"]     = lost;
    doc["cc_loss_pct"] = 100;
    if (noiseN) doc["cc_noise_dbm"] = noiseDbm;
    doc["cc_freq_mhz"] = freqMhz;
    lab.publish(doc);
  }
  resetWindow();
}

// Band scan: الطاقة فـ كل frequency (ghir RSSI). كيرسم bars فـ Serial.
void bandScan() {
  Serial.println("# band scan (RSSI ghir، بلا فك) — المجال القانوني 433.1→434.7 MHz");
  for (float f = BAND_MIN_MHZ; f <= BAND_MAX_MHZ + 0.001; f += 0.1) {
    ELECHOUSE_cc1101.setMHZ(f);
    ELECHOUSE_cc1101.SetRx();
    delay(3);
    int best = -200;
    for (int i = 0; i < 20; i++) {              // max ديال 20 قراءة (~20ms)
      int r = ELECHOUSE_cc1101.getRssi();
      if (r > best) best = r;
      delay(1);
    }
    int bars = constrain((best + 110) / 2, 0, 40);   // -110 dBm → 0 · -30 dBm → 40
#ifdef ROLE_OBSERVER
    feedLoopWDT();                                   // scan طويل نسبياً (~0.5 s)
#endif
    Serial.printf("%7.2f MHz %5d dBm |", f, best);
    for (int i = 0; i < bars; i++) Serial.print('#');
    Serial.println();
  }
  ELECHOUSE_cc1101.setMHZ(freqMhz);
  ELECHOUSE_cc1101.SetRx();
  haveLast = false;   // packets ضاعو وسط الـ scan → ما نحسبوهمش loss
  resetWindow();
  Serial.println("# scan done");
}

void handleSerial() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (handleCommonCommand(cmd)) { haveLast = false; resetWindow(); return; }
  if (cmd == "s") bandScan();
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  Serial.setTimeout(50);
  delay(200);
  if (!radioSetup()) haltWithError("ERR: CC1101 ما جاوبش — شوف wiring / 3.3V");
  ELECHOUSE_cc1101.SetRx();
  lab.begin(CC_DEVICE_ID, CC_MQTT_PASSWORD);
  resetWindow();
  Serial.printf("# observer ready · %.2f MHz\n", freqMhz);
  Serial.println("millis,rx,lost,loss_pct,rssi_avg,rssi_min,lqi_avg,noise_dbm,snr_db");
}

void loop() {
  handleSerial();
  lab.loop();
  if (ELECHOUSE_cc1101.CheckReceiveFlag() && ELECHOUSE_cc1101.CheckCRC()) onPacket();
  sampleNoise();
  if (millis() - windowStart >= WINDOW_MS) report();
}
#endif
