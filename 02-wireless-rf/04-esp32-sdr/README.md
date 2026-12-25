# 04 — 🔬 ESP32 Wi-Fi Spectrum Experiment (ESP-SDR)

> **الحالة:** ⬜ PLANNED (التجربة). الـ host tool `IMPLEMENTED`: 10 tests كيثبتو أن الـ parser والأداة كيخدمو مع **جهاز مزور** كيتبع الـ protocol المكتوب. **ما كيثبتوش** أن ESP32 ديالنا متوافق: هادشي كيتعرف ghir على board حقيقية.
> **V0.7.2** · تجربة مستقلة: **ما كتمسش** الـ firmware ديال المختبر، ولا MQTT، ولا Grafana.

## 🤔 الجواب على السؤال القديم
فـ V0.7 كتبنا هنا: "واش ESP32 يقدر يعطي I/Q خام؟ ❓". قرينا الـ repo [ESPARGOS/esp-sdr](https://github.com/ESPARGOS/esp-sdr) (commit `3ab3b65`، 2026-11-16):

| الادعاء | النتيجة | المصدر |
|---|---|---|
| ESP32 كيعطي I/Q خام | ✅ عبر **debug path ماشي موثق** فـ الراديو، ماشي API رسمي ديال Espressif | README · `docs/how-it-works.md` |
| ESP32 الكلاسيكي (WROOM-32) مدعوم | ✅ UART ghir (GPIO1/3)، 16 / 40 / 80 MS/s | جدول "Supported chips" |
| Receive-only | ✅ | README |
| الترددات | ~1.85–2.5 GHz ghir (الـ PLL). **433 MHz: لا** → CC1101 باقي هو اللي كيشوف 433 | README · `rx-controls.md` |
| تسجيل متواصل | ❌ على ESP32: **snapshots بفجوات** (≤ 16380 sample كل مرة). المتواصل ghir S3/C6/C61/S31 عبر USB | README |
| الـ gain بـ dB | ❌ ماشي معاير → قيم **نسبية** | README |
| الترخيص | GPL-3.0-or-later. **الطريقة** ماشي محمية، **الكود** محمي | README → License |
| أجزاء AI-generated | ⚠️ هما بنفسهم كيقولو: فاهمين مزيان C61، الباقي port | README |

**الخلاصة:** صحيح، وكيخدم بالـ ESP32 اللي عندنا. 0 DH. ولكن هو أداة **ملاحظة تقريبية** (snapshots، dB نسبي)، ماشي SDR ديال قياس.

## ⚖️ GPL: كيفاش درناها
| الحاجة | الترخيص | علاش مزيان |
|---|---|---|
| firmware ديال ESP-SDR | GPL (ديالهم) | كنفلاشيوه **كيما هو** من الـ installer ديالهم. ما كنحطوش نسخة منو فـ هاد الـ repo |
| [`espsdr_spectrum.py`](espsdr_spectrum.py) | MIT (ديالنا) | مكتوب من **الـ protocol المنشور** (`docs/protocol.md`، `docs/spectrum.md`) ghir، بلا ما ننقلو كود ديالهم. كيهضر معاه عبر serial بحال أي برنامج |

إلا شي نهار بدلنا الـ firmware ديالهم ووزعناه → خاص الكود المعدل يكون GPL.

## 🔒 الحدود (= `SAFETY.md`)
- **Receive-only.** الـ firmware ما كيرسلش.
- كنخزنو **القدرة لكل تردد** ghir (متوسط + max على بزاف ديال FFTs). **ما كنخزنوش I/Q خام**، وما كنفكو (demodulate) حتى إشارة.
- ما كاين لا SSID لا MAC لا محتوى: الطيف ما فيهش هاد الشي أصلاً.
- 2.4 GHz ISM ghir.

## ⚠️ قبل ما تبدا: 3 حوايج يقدرو يوقفوك
| # | المشكل | التحقق | الحل |
|---|---|---|---|
| 1 | **السرعة: 2 Mbaud.** الـ firmware ديما كيبدا بـ 2000000. الـ boards ديالنا فيهم CP2102. حسب علمي CP2102 القديم كيوصل ~1 Mbaud، و **CP2102N** كيوصل 3 Mbaud. **الاسم بوحدو ما كيكفيش** | (أ) الرقم الكامل على الـ chip (مثلاً `CP2102N-A02-GQFN28` ولا `CP2102-GMR`). (ب) `lsusb -v -d 10c4:ea60 \| grep -i product`. (ج) **الحكم = تجربة:** `--info` × 5 مرات بلا خطأ، و sweep كامل بلا frames خايبين بزاف | 2 Mbaud خدام فعلياً → ✅. ما خدامش → **Plan B** لتحت |
| 2 | **الضو.** الراديو كيجبد تيار بزاف ملي كيبدا → brownout و reboot | `boot_reason` / الـ LED كيتعاود | USB مزيان (ماشي hub ضعيف)، ماشي 3.3V ديال adapter |
| 3 | **الـ board كتخرج من المختبر.** الفلاش كيمسح الـ firmware ديالنا | — | استعمل board ماشي فـ اختبار دابا. من بعد: `pio run -t upload` كيرجع كلشي |

**Plan B (2 Mbaud ما خدامش):** نبنيو الـ firmware ديالهم من الكود بـ `CONFIG_ESP_SDR_UART_BAUD=1000000` (ESP-IDF، commit اللي فـ `firmware-targets.json`)، ونخدمو بـ `--baud 1000000`.
- **اختياري:** default ديالهم (2 Mbaud) ما كيتبدلش. الـ build ديال 1 Mbaud = نسخة خاصة بينا، ما كتمشيش لـ repo.
- **قابل للاختبار:** نفس الحكم ديال #1(ج) بـ `--baud 1000000`، ونكتبو فـ الـ journal أشمن سرعة خدمات.
- استعمال شخصي بلا توزيع → GPL ما كيطلب والو. ما زال ما تبناش ولا تجرب.

## 🧪 التجربة (board وحدة، ~1 ساعة)
| الخطوة | شنو تدير | معيار القبول |
|---|---|---|
| 0 | اختار board (ماشي فـ اختبار). عمّر الموديل ديالها فـ `config/devices.yaml` | WROOM-32 / 32E / 32D مكتوب |
| 1 | **Flash:** Chrome → [browser installer](https://espargos.net/espsdr/app/flash.html) → profile `esp32` | ما كاينش خطأ فـ الفلاش |
| 2 | **Viewer:** [browser viewer](https://espargos.net/espsdr/app/) → connect | كتشوف طيف حول 2442 MHz |
| 3 | **Linux:** `pip install pyserial` · `python espsdr_spectrum.py --port /dev/ttyUSB0 --info` | `INFO` كيرجع `…SDR … burst 16380`؛ `SPECINFO?` فيه profiles |
| 4 | **Baseline:** `--gain <index> --label baseline --out base1.csv` (index من `LIMITS?`، وسط الـ range) × 3 مرات | الجدول ديال 13 channel كيطلع؛ الفرق بين 3 runs ≤ 3 dB على نفس channel |
| 5 | **إشارة ديالنا: قبل → خلال → من بعد** (نفس `--gain`، نفس البلاصة) | peak قرب 2476 MHz كيبان فـ `nrf_on` **ghir**، وكيختفي فـ `nrf_before` و `nrf_after`. **هادا هو الاختبار الحقيقي** |

**خطوة 5 بالتفصيل:**
| | الإعداد | الأمر |
|---|---|---|
| ① تأكد من NRF24 | Serial ديال ping: `c76` → كيطبع `channel=76 (2476 MHz)` · `p0` → `PA=MIN` | — |
| ② قبل | NRF24 مطفي | `--label nrf_before --note "ch76 PA=MIN antenna=<نوع> dist=0.5m" --out nrf_before.csv` |
| ③ خلال | ping + pong شاعلين، الـ ping على **0.5 m** من الـ ESP-SDR | `--label nrf_on --note "…" --out nrf_on.csv` |
| ④ من بعد | NRF24 مطفي من جديد | `--label nrf_after --note "…" --out nrf_after.csv` |
| ⑤ إلا ما بان والو | `p1` (PA=LOW)، عاود ②–④. ما تطلعش لـ MAX بلا حاجة | سجل الـ PA فـ `--note` |

الهوائي: كتب النوع (PCB ولا خارجي) والاتجاه فـ `--note`. NRF24 كيرسل packets قصار → قرا `power_db_max`، ماشي ghir المتوسط.
| 6 | **مقارنة مع Wi-Fi Observatory** (board أخرى فيها `wifi-obs`، فـ نفس الوقت) | الـ channel اللي فيه بزاف ديال الشبكات (Grafana) = فيه قدرة أكثر فـ CSV؟ سجل: نعم / لا / جزئياً |
| 7 | `journal/experiments/<اليوم>-espsdr.md` + الـ CSV | النتيجة مكتوبة، حتى إلا كانت "ما خدمش" |

إلا نجحو 3 + 4 + 5 → الحالة ولات `TESTED` (= "hardware-tested" حسب [`docs/STATUS.md`](../../docs/STATUS.md))، مع **الأدلة**: الـ CSV + صفحة الـ journal. بلا أدلة → تبقى `PLANNED`.

## 🧰 الأداة
```bash
pip install pyserial
python espsdr_spectrum.py --port /dev/ttyUSB0 --info                    # واش كيجاوب؟ LIMITS / SPECINFO
python espsdr_spectrum.py --port /dev/ttyUSB0 --gain <i> --out base.csv # sweep: 2422 / 2442 / 2462 MHz × 40 MS/s
python espsdr_spectrum.py --port /dev/ttyUSB0 --switch-1m …             # bridge كيضيع bytes فـ 2 Mbaud
python -m pytest -q 02-wireless-rf/04-esp32-sdr                         # tests بلا hardware
```
**الـ CSV** (كل سطر كامل بوحدو، باش المقارنة تكون قابلة للتكرار):
| العمود | المعنى |
|---|---|
| `timestamp` | وقت اللقطة (ISO، مع المنطقة الزمنية) |
| `label` | `baseline` / `nrf_before` / `nrf_on` / `nrf_after` … |
| `freq_mhz` · `center_mhz` | تردد الـ bin · مركز اللقطة |
| `power_db_mean` · `power_db_max` | قدرة **نسبية** (dB، ماشي dBm) |
| `gain` | index ثابت ولا `AGC` |
| `rate_hz` · `fft_bins` · `ffts` · `samples` | عدد العينات اللي دخلو فـ القياس (`samples = ffts × bins`) |
| `gaps` | 1 = snapshots بفجوات (ESP32 ديما) |
| `fw_version` | من `VERSION?` ديال الـ firmware |

السطر الأول `# {meta}`: نفس المعلومات + `note` (الإعداد) + `INFO` + السرعة ديال UART.
**الطباعة:** جدول قدرة لكل Wi-Fi channel (1–13). ⚠️ الـ channels كيتداخلو (5 MHz بيناتهم، 20 MHz عرض) → إشارة فـ ch 6 كتبان حتى فـ 4–8. قرا **peak** ديال التردد، ماشي "أحسن channel".

| القرار | علاش |
|---|---|
| `--gain` ثابت فـ المقارنات | AGC كيبدل الـ gain بين snapshots → جوج قياسات ما يتقارنوش |
| 10% من كل جنب ديال اللقطة كيتلوحو | الـ filter كيطيح فـ الأطراف → قيم غالطة |
| المتوسط بـ linear، ماشي بـ dB | متوسط ديال dB كيصغر الإشارات المتقطعة (Wi-Fi bursts) |
| CRC غالط → frame كيتلوح، ماشي crash | UART يقدر يضيع bytes |

## 🚫 ماشي دابا
- MQTT / Grafana / Lab Report: من بعد ما نتأكدو أن الالتقاط مستقر (خطوة 4) وأن الأرقام عندها معنى (خطوة 5–6).
- ESP32-S3 (تسجيل متواصل): ترقية اختيارية، ماشي شراء دابا.
- RTL-SDR: باقي فـ "ناقصين" ([`INVENTORY.md`](../../INVENTORY.md)).
- Wi-Fi CSI (الفكرة القديمة ديال هاد الصفحة): باقية فكرة. 0 DH حتى هي، ولكن ماشي فـ V0.7.2.
