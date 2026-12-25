# 🎯 Calibration — نعرفو الأرقام ديالنا شحال صحاح

> ما عندناش أجهزة مرجعية (signal generator، spectrum analyzer). إذن المعايرة ديالنا **نسبية**: نقيسو الـ baseline ديال كل جهاز، ونقارنو التغيير، ماشي القيمة المطلقة.
> كل معايرة = ملف فـ `journal/calibration/YYYY-MM-DD-<device>.md` (template لتحت).

## 📡 CC1101: RSSI و Noise floor
**شنو كنعرفو:** المكتبة كتحول الـ register لـ dBm بـ offset ثابت (**74 dB**) وقسمة int → resolution **1 dB**. الـ offset الحقيقي كيتبدل شوية حسب الـ data rate والـ module. يعني `-71 dBm` = تقريب، ولكن **الفرق** بين جوج قياسات (SNR، قبل/بعد الحيط) صحيح أكثر.

| # | القياس | الإعداد | المدة | سجل |
|---|---|---|---|---|
| C1 | **Noise floor baseline** | observer + هوائي، beacon **طافي** | 5 د | median و min/max ديال `cc_noise_dbm` |
| C2 | Noise بلا هوائي | نفس الشي، الهوائي محيد (بلا إرسال!) | 2 د | الفرق مع C1 = شحال الهوائي كيجيب ضجيج من البيئة |
| C3 | **Reference link** | beacon `p0`، 1 m، نفس البلاصة ديما، هوائيات عموديين | 5 د | `cc_rssi_dbm` avg + stdev → هادا هو "0" ديالنا |
| C4 | جوج observers | بدل الـ module ديال observer بالثالث (عندنا 3) وعاود C3 | 5 د | الفرق بين modules (offset ديال كل module) |

- عاود C1 و C3 **كل شهر** ولا ملي تبدل هوائي/module/firmware.
- قاعدة: تغيير فـ RSSI أقل من **±2 dB** مقارنة مع C3 = ماشي حدث (noise ديال القياس).

## 📶 NRF24
| # | القياس | كيفاش |
|---|---|---|
| N1 | Baseline loss | ping/pong على 1 m، `p1`، channel 76، 10 د → `nrf_loss_pct` avg (خاص < 5%) |
| N2 | Baseline RTT | من نفس الـ run: `nrf_rtt_ms` avg + jitter (`hw_check.py 2` كيحسبو) |

NRF24 ما كيعطيش RSSI (ghir bit "carrier > −64 dBm")، إذن loss و retries هوما المقياس.

## 📶 Wi-Fi
| # | القياس | كيفاش |
|---|---|---|
| W1 | RSSI مقابل الهاتف | الهاتف حدا الـ ESP32، app ديال Wi-Fi analyzer → قارن مع `wifi_rssi_dbm` (10 scans) |
| W2 | Channel | صفحة الإدارة ديال الـ router = `wifi_own_ch` |

الفرق W1 (مثلاً ESP32 = هاتف − 4 dB) = offset ديال هاد الـ board. كتبو، وما تبدلوش فـ الكود.

## 🌡️ DHT11
| # | القياس | كيفاش |
|---|---|---|
| D1 | مقابل thermometer آخر | جوج حدا بعض، 30 د بلا حركة → الفرق avg |

## 📝 Template: `journal/calibration/YYYY-MM-DD-<device>.md`
```md
# Calibration — <device> — YYYY-MM-DD
- Board: <id من config/devices.yaml> · fw_version: <...>
- Module / هوائي: <...>
- البلاصة: <البيت، العلو، الاتجاه>

| # | القياس | النتيجة | ملاحظة |
|---|---|---|---|
| C1 | noise baseline | median -100 dBm (min -101 / max -98) | |
| C3 | reference 1 m | -45 ± 1 dB | |

- الجاي: <إمتى نعاودو>
```
