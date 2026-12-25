# 04 — 🔬 ESP32 "SDR" / Wi-Fi CSI — بحث قبل الكود

> **الحالة:** ⬜ PLANNED. ما كاين حتى سطر كود. هاد الصفحة = شنو نتحققو منو قبل ما نبداو.

## 🤔 علاش ماشي كود دابا؟
الاقتراح كان "ESP32 SDR (ESPARGOS / esp-sdr)". المشكل: **ما تحققناش** من هاد المشاريع بعد. والقاعدة ديال المختبر: ما نكتبوش `IMPLEMENTED` على حاجة ما فهمناهاش.

| الادعاء | واش صحيح؟ | كيفاش نتحققو |
|---|---|---|
| ESP32 يقدر يولي SDR (IQ samples خام) | ❓ الراديو ديال ESP32 مسدود، و Espressif ما كتعطيش IQ خام فـ API رسمي | نقراو الكود ديال المشروع: واش كيستعمل API رسمي ولا reverse-engineering؟ |
| ESPARGOS = array ديال ESP32 لقياس اتجاه Wi-Fi | ❓ نقراو الـ paper/repo الرسمي | واش خاص board خاصة (PCB) ولا ESP32 عاديين كيكفيو؟ |
| ESP32 كيعطي **CSI** (Channel State Information) | ✅ كاين فـ ESP-IDF (`esp_wifi_set_csi_*`) | أسهل طريق، بلا شراء |

## 🧭 الطريق الواقعي (0 DH): Wi-Fi CSI ديال الـ router ديالنا
CSI = كيفاش كل sub-carrier ديال Wi-Fi تبدل فـ الطريق (amplitude + phase). إنسان كيتحرك فـ البيت كيبدلو → **"رادار" بلا camera**.

| المرحلة | المهمة | معيار القبول |
|---|---|---|
| 0 | نقراو docs ديال ESP-IDF CSI + جوج repos مفتوحين | ملخص فـ هاد الصفحة: شنو كيخدم مع Arduino core 3.x، شنو خاصو ESP-IDF |
| 1 | ESP32 كيطبع CSI ديال **packets ديال الـ router ديالنا ghir** (filter بالـ BSSID ديالنا فـ الذاكرة) | 64 قيمة amplitude فـ Serial |
| 2 | Metric وحدة: `csi_motion` (variance ديال amplitude فـ 1 s) | الخط كيطلع ملي نتحركو، ثابت ملي البيت خاوي |
| 3 | → MQTT → Grafana (panel فـ Wireless Observatory) + قاعدة فـ Lab Report | تجربة: نخرج/ندخل 5 مرات، نقارنو |

## 🔒 الحدود (ما كتبدلش)
- **Receive-only.** ما كنصيفطو والو خارج الـ Wi-Fi العادي ديال الجهاز.
- CSI ghir من **الـ router ديالنا** (filter بالـ BSSID). Packets ديال الجيران كيتلوحو قبل ما يتخزنو.
- ما كنخزنوش MAC، SSID، ولا محتوى packets. ghir أرقام مجمعة (variance).
- Motion = معلومة حساسة (واش كاين شي حد فالدار) → كتبقى فـ المنصة ديالنا (LAN / WireGuard)، ماشي public.

## 🛒 واش خاصنا نشريو؟
لا. ESP32 عندنا. RTL-SDR باقي فـ "ناقصين" ([`INVENTORY.md`](../../INVENTORY.md)) — والبديل دابا: `s` (band scan) فـ [CC1101 observatory](../02-cc1101-observatory/).
