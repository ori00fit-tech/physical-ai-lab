# 02 — CC1101 433 MHz Observatory (beacon → observer)

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال Sub-GHz (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

> **الحالة:** 🟡 IMPLEMENTED: **تـcompila ghir** (CI)، ما تجربش على hardware حقيقي. يولي ✅ TESTED ghir ملي يدوز على جوج ESP32 + جوج CC1101 حقيقيين ويتكتب فـ `journal/`.

## 🎯 الهدف
جوج CC1101 ديالنا فـ **433 MHz**. beacon كيصيفط، و observer كيقيس جودة الرابط والضجيج:

| Metric | المعنى | مزيان |
|---|---|---|
| `cc_loss_pct` | % ديال الـ packets اللي ضاعو (من الأرقام ديال seq) | < 1% |
| `cc_rssi_dbm` / `cc_rssi_min_dbm` | قوة الإشارة (متوسط / أضعف) | > −90 dBm |
| `cc_noise_dbm` | الضجيج ملي ما كاين حتى packet (noise floor) | ~ −100 dBm |
| `cc_snr_db` | RSSI − noise = الهامش | > 10 dB |
| `cc_lqi` | جودة الـ packet (**صغير = أحسن**) | < 20 |
| `cc_freq_mhz`, `cc_tx_pa_dbm` | الإعدادات اللي تقاس بيها | — |

كل 10 ثواني: سطر CSV فـ Serial + `lab/<CC_DEVICE_ID>/telemetry` → Grafana → **Wireless Observatory**.

## 🧰 المعدات (كلها عندنا)
- 2 × ESP32 (ELEGOO) · 2 × CC1101 433 MHz (عندنا 3)
- هوائي 433 MHz لكل module (spring ولا سلك **17.3 cm**، شوف LEARN M2)

## 🔌 Wiring (نفس الشي فـ جوج)

| CC1101 | ESP32 | ملاحظة |
|---|---|---|
| VCC | **3V3** | 1.9–3.6V. ❌ ماشي 5V |
| GND | GND | |
| SCK | GPIO 18 | |
| MOSI (SI) | GPIO 23 | |
| MISO (SO / GDO1) | GPIO 19 | |
| CSN | **GPIO 15** | `PIN_CC_CSN` (ماشي 5: CSN خاص بيه باش يقدر يعيش مع NRF24 فـ نفس الـ bus) |
| GDO0 | GPIO 14 | `PIN_CC_GDO0`: "packet وصل / تصيفط" |
| GDO2 | — | |

- الـ pins ديال الـ module مقاربين (1.27/2.54 mm حسب النسخة): continuity test قبل الضو.
- ركب الهوائي **قبل** الإرسال.

## ▶️ التشغيل
```bash
cd 02-wireless-rf/02-cc1101-observatory
pio run -e beacon   -t upload     # ESP32 #A
pio run -e observer -t upload     # ESP32 #B (محتاج secrets.h)
pio device monitor                # على observer
```

**جهاز منفصل فـ المنصة:**
```bash
cd platform/server && ./add-device.sh cc-observer
```
وفـ `shared/include/secrets.h`:
```c
#define CC_DEVICE_ID      "cc-observer"
#define CC_MQTT_PASSWORD  "<اللي عطاك add-device.sh>"
```

### أوامر Serial
| أمر | فين | شنو كيدير |
|---|---|---|
| `f433.92` | **جوج** | Frequency (MHz)، ghir 433.10..434.74 |
| `p0` | beacon | قوة الإرسال: −30 / −20 / −10 / **0** / 5 / 7 / 10 dBm |
| `s` | observer | Band scan: الطاقة فـ 433.1→434.7 MHz، بالرسم فـ Serial |

## ⚙️ الإعدادات ديال الراديو
| | القيمة | علاش |
|---|---|---|
| Modulation | 2-FSK | مقاومة للضجيج أكثر من OOK |
| Data rate | 9.6 kbps | بطيء = مدى أطول |
| Deviation | 25.4 kHz | |
| RX bandwidth | 101.6 kHz | ≥ 2 × deviation + data rate |
| Sync word | `0x4C42` | كيفلتر الإشارات ديال الناس فـ الـ hardware |
| Packet | 9 bytes: `LAB1` + seq + PA | الـ observer كيرمي أي حاجة ماشي ديالنا |

## ✅ تجارب القبول
| # | التجربة | المتوقع |
|---|---|---|
| 1 | جوج على المكتب (1m)، `p-30` | loss < 1%، RSSI عالي (~ −40) |
| 2 | `s` على observer (beacon طافي) | noise floor ~ −100 dBm فـ كل المجال |
| 3 | `s` و beacon شاعل | قمة (peak) فـ 433.92 |
| 4 | بيت ثاني، `p0` | RSSI كيهبط. loss غالباً باقي صغير، ولكن كيتعلق بالحيط والهوائي: سجل النتيجة كيما جات |
| 5 | قارن مع NRF24 فـ نفس البلايص | واش 433 MHz كتدوز الحيوط أحسن من 2.4 GHz؟ |
| 6 | Grafana → Wireless Observatory | panels ديال CC1101 عامرين |

## 🛟 مشاكل معروفة
| العرض | السبب |
|---|---|
| `ERR: CC1101 ما جاوبش` + version 0x00/0xFF | wiring SPI ولا VCC |
| beacon واقف (ما كيطبعش `sent`) | GDO0 ماشي مربوط: `SendData` كيتسنى GDO0 |
| `rx = 0` ديما | frequency مختلفة بين جوج (`f…`)، ولا GDO0 ماشي GPIO 14 فـ observer |
| RSSI مزيان ولكن loss عالي | interference: دير `s` وشوف واش كاين peak آخر، وبدل `f` |

## ⚖️ القانون (`SAFETY.md`)
- الإرسال ghir بين أجهزتنا، فـ **433.05–434.79 MHz** (ISM / SRD)، بقوة صغيرة (default **0 dBm = 1 mW**).
- Duty cycle ≈ **4%** (packet ~20 ms كل 500 ms). المرجع الأوروبي (CEPT ERC Rec 70-03) كيسمح بـ 10 mW مع ≤ 10%. ANRT كتعتمد قواعد مشابهة. **تأكد من الشروط الحالية ديال ANRT** قبل ما تطلع فوق 0 dBm.
- **ممنوع:** التقاط، فك، ولا إعادة إرسال إشارات ديال الناس (télécommandes، سيارات، أبواب، إنذارات). الكود كيرمي أي packet ماشي ديالنا.
- `s` (band scan) = قياس الطاقة ghir (RSSI)، بلا فك حتى إشارة.
