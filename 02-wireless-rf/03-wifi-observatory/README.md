# 03 — Wi-Fi Observatory (2.4 GHz)

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال Wi-Fi (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

> **الحالة:** 🟡 IMPLEMENTED: **تـcompila ghir** (CI)، ما تجربش على hardware حقيقي. يولي ✅ TESTED ghir ملي يدوز فـ الدار ويتكتب فـ `journal/`.

## 🎯 الهدف
ESP32 **واحد** (بلا أي قطعة زايدة) كيجاوب على: "واش الـ Wi-Fi ديالنا مزيان؟ وأشمن channel أحسن؟"

| Metric | المعنى |
|---|---|
| `wifi_rssi_dbm` | قوة الـ router ديالنا عند الـ ESP32 |
| `wifi_own_ch` | الـ channel ديال الـ router ديالنا |
| `wifi_ap_count` | شحال من شبكة جارة كتبان (عدد ghir) |
| `wifi_overlap_aps` | شحال منهم كيتداخلو مع الـ channel ديالنا (\|Δch\| < 5) |
| `wifi_strongest_dbm` | قوة أقوى جار كيتداخل معانا (رقم ghir) |
| `wifi_best_ch` | أحسن channel من 1 / 6 / 11 (أقل تداخل) |
| `wifi_ch01_aps` … `wifi_ch13_aps` | عدد الشبكات فـ كل channel (للـ histogram) |

كل 30 ثانية: histogram فـ Serial + `lab/<WIFI_OBS_DEVICE_ID>/telemetry` → Grafana → **Wireless Observatory**.

## 🔒 الخصوصية: علاش "أرقام مجمعة ghir"؟
| ✅ كنديرو | ❌ ما كنديروش |
|---|---|
| **Passive scan**: كنسمعو الـ beacons اللي كل router كيذيعهم للجميع | ما كنصيفطوش probe requests |
| كنحسبو **عدد** الشبكات وقوتها فـ كل channel | ما كنسجلوش **SSID** (السمية) ولا **MAC** ديال حتى شبكة |
| كنمسحو النتائج من الذاكرة بعد كل scan (`scanDelete`) | ما كنلتقطوش traffic ديال الناس (لا sniffer، لا frames) |

الـ BSSID ديال الـ router **ديالنا** كيتقارن فـ الذاكرة ghir باش ما نحسبوش راسنا، وما كيتصيفطش.

## ▶️ التشغيل
```bash
cd platform/server && ./add-device.sh wifi-obs
```
وفـ `shared/include/secrets.h`:
```c
#define WIFI_OBS_DEVICE_ID  "wifi-obs"
#define WIFI_OBS_PASSWORD   "<اللي عطاك add-device.sh>"
```
```bash
cd 02-wireless-rf/03-wifi-observatory
pio run -t upload && pio device monitor
```

غادي تشوف بحال هادا كل 30s:
```
# scan: 9 جيران · router: ch 6، -54 dBm · ⭐ أحسن: ch 11
ch  1  3 |███
ch  6  4 |████  ← router ديالنا
ch 11  1 |█  ⭐
```
بلا Wi-Fi؟ كيخدم offline بعد 20s (Serial ghir).

## ✅ تجارب القبول
| # | التجربة | المتوقع |
|---|---|---|
| 1 | ESP32 حدا الـ router | `wifi_rssi_dbm` > −50 |
| 2 | بيت بعيد | RSSI كيهبط. سجل كل بيت (خريطة!) |
| 3 | الصباح مقابل العشية | `wifi_ap_count` واش كيتبدل؟ |
| 4 | الـ micro-ondes خدام حدا الـ ESP32 | واش RSSI كيتقلب؟ |
| 5 | Grafana → Wireless Observatory | histogram + RSSI عامرين |

## 🛟 مشاكل معروفة
| العرض | السبب |
|---|---|
| `wifi_own_ch` ما كيبانش | الـ ESP32 ما متصلش (Wi-Fi غالط فـ `secrets.h`) |
| MQTT كيتقطع شوية مع كل scan | عادي: الراديو كيمشي للـ channels الأخرى ~1.6s، و MQTT كيرجع بوحدو |
| `wifi_ap_count = 0` | ESP32 كيشوف ghir 2.4 GHz. الـ router ديالك 5 GHz ghir؟ |
