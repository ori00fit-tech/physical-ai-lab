# 📏 Data Quality — واش نثيقو فـ هاد الرقم؟

> كل metric فـ Grafana عندو: وحدة، مصدر، أقل عينة، وقيم ماشي صالحة. إلا رقم ما فيهش هادشي → ما نبنيوش عليه حكم.
> المعايرة (calibration): [`CALIBRATION.md`](CALIBRATION.md).

## 🧪 حقيقي ولا synthetic؟
| النوع | القاعدة | فين |
|---|---|---|
| **حقيقي** | جهاز مسجل فـ [`config/devices.yaml`](../config/devices.yaml) + `./add-device.sh` | المنصة ديالك |
| **Synthetic** (اختبار) | الـ id كيبدا بـ **`sim-`** (مثلاً `sim-nrf-ping`) | Docker ديال التجارب ghir |
| الصور والأمثلة فـ الـ docs | مكتوب عليهم "بيانات مصنوعة" | README / PR |

- `tools/hw_check.py` **ما كيعطيش ✅ PASS** لجهاز `sim-*` (كيولي 📝 MANUAL + تحذير).
- `tools/registry_check.py` كيرفض `sim-*` فـ `devices.yaml`.
- ما تخلطش: DB ديال الاختبار ≠ DB ديال المختبر. إلا دخلات بيانات synthetic بالغلط: `DELETE FROM telemetry WHERE device LIKE 'sim-%';`

## 📊 كل metric
**المصدر** = شكون كيحسبو. **الـ window** = على شحال من وقت. **n_min** = أقل عدد ديال النقط فـ التحليل (Lab Report: 30 · hw_check: 5).

### NRF24 (`nrf-ping`، كل ~10 s = 100 ping)
| Metric | الوحدة | المصدر | صالح | ماشي صالح / انتباه |
|---|---|---|---|---|
| `nrf_loss_pct` | % | ping بلا pong فـ الـ window | 0–100 | `nrf_sent` = 0 → ما كاين حتى معنى |
| `nrf_noack_pct` | % | ما وصلش حتى ACK (ذهاب) | 0–100 | |
| `nrf_rtt_ms` / `nrf_rtt_max_ms` | ms | `micros()` ping → pong | > 0 | كيتحسب ghir على اللي رجعو |
| `nrf_retries` | عدد (متوسط/packet) | ARC ديال الـ chip | 0–15 | |
| `nrf_channel` · `nrf_pa` | رقم · level 0–3 | الإعدادات | | ماشي قياس: كيتسجل باش نعرفو الظروف |

### CC1101 (`cc-observer`، window 10 s)
| Metric | الوحدة | المصدر | صالح | ماشي صالح / انتباه |
|---|---|---|---|---|
| `cc_rssi_dbm` · `cc_rssi_min_dbm` | dBm | register RSSI، مقروء **قبل** `ReceiveData` | ~ −120 … −10 | **resolution 1 dB** (المكتبة كتقسم على 2 بـ int). **نسبي**: شوف CALIBRATION |
| `cc_noise_dbm` | dBm | median ديال RSSI فـ الفراغ (كل 50 ms، ≥ 30 ms من بعد packet) | ~ −110 … −80 | كيتأثر بالـ RxBW (101 kHz) |
| `cc_snr_db` | dB | `rssi − noise` | ≥ 0 | جوج قياسات نسبيين → الفرق أصح من كل واحد بوحدو |
| `cc_lqi` | 0–127 | LQI ديال الـ chip (أقل = أحسن) | 0–127 | |
| `cc_rx` · `cc_lost` · `cc_loss_pct` | عدد · % | seq gaps (`MAX_GAP` 1000) | | window بلا حتى packet = 100% (beacon طافي؟) |
| `cc_freq_mhz` · `cc_tx_pa_dbm` | MHz · dBm | الإعدادات | 433.10–434.74 | `cc_tx_pa_dbm` = آخر قيمة جات فـ packet |

### Wi-Fi (`wifi-obs`، scan كل 30 s)
| Metric | الوحدة | المصدر | ماشي صالح / انتباه |
|---|---|---|---|
| `wifi_ap_count` · `wifi_chNN_aps` · `wifi_overlap_aps` | عدد | scan سلبي (120 ms/channel) | scan واحد كيقدر يخطا شبكة → شوف المتوسط على 5+ scans |
| `wifi_rssi_dbm` · `wifi_strongest_dbm` | dBm | RSSI ديال الـ router ديالنا / أقوى جار | ±5 dB بين scan و scan عادي |
| `wifi_best_ch` · `wifi_own_ch` | channel | حساب (1/6/11) | |
| **ما كيتخزنش** | — | SSID، MAC/BSSID، أسماء | الـ BSSID ديالنا كيتقارن فـ الذاكرة ghir |

### Device health (كل جهاز فيه LabLink + `lab-node`)
| Metric | الوحدة | ماشي عادي إلا… |
|---|---|---|
| `uptime_s` | s | رجع لـ 0 → reboot (شوف `boot_reason`) |
| `free_heap` · `min_free_heap` | bytes | `min_free_heap` كيهبط بلا ما يحبس → memory leak |
| `rssi` | dBm | < −80 → Wi-Fi ضعيف، الرسائل غادي تضيع |
| `wifi_disconnects` · `mqtt_connects` | عدد (من الـ boot) | كيطلعو بزاف → مشكل شبكة، ماشي راديو |
| `boot_reason` | code | 4 panic · 6 watchdog · **9 brownout** (جدول فـ [`HARDWARE-SAFETY.md`](HARDWARE-SAFETY.md)) |
| `fw_version` | MAJOR·10000 + MINOR·100 + PATCH | 701 = 0.7.1. جوج boards بـ versions مختلفين = ما تقارنش |

### Lab node (`esp32-node-1`)
| Metric | الوحدة | انتباه |
|---|---|---|
| `temp_c` · `humidity` | °C · % | DHT11: ±2 °C، ±5 % (datasheet). قراءة فاشلة = ما كتتصيفطش (ماشي 0) |
| `motion_count` | عدد | events كيتخزنو فـ queue (16) ملي MQTT مقطوع |

## 🚫 القيم اللي كيرفضها `ingest`
NaN/Infinity · أرقام كبار بزاف · أسماء فيها حروف غريبة · payload > 4 KB · > 32 metric (التفاصيل: [`platform/README.md`](../platform/README.md)).

## ⏳ البيانات القديمة (stale)
| الحالة | فين كتبان |
|---|---|
| جهاز ما صيفطش > 60 s | `/api/devices` → `online: false` · Grafana → panel "Device health" (Wireless Observatory) |
| آخر نقطة قديمة | Grafana: الخط كيتقطع (ما كنوصلوش النقط) |
