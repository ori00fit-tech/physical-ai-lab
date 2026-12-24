# 🎮 L9 Quest: "المختبر فالجيب" 📱

> الـ ESP32 ديالك كيصيفط الأرقام، كتتخزن، وكتشوفها فـ الهاتف من أي بيت فـ الدار.
> هادا **المختبر الحقيقي**. الأوامر الكاملة: [README.md](README.md) → "Quick start — Phase 1".

```
 M1 🗺️ ──► M2 📮 ──► M3 📦 ──► M4 🗄️ ──► M5 📱 ──► 🏆 Boss
 الطريق     MQTT       Docker     Database   Dashboard   المحقق live
```

## 🎮 التقدم ديالك
- [ ] **M1** 🗺️ الطريق ديال رقم واحد (10 د)
- [ ] **M2** 📮 MQTT: البوسطة (20 د)
- [ ] **M3** 📦 Docker: الصناديق (30 د)
- [ ] **M4** 🗄️ Database: الأرشيف (20 د)
- [ ] **M5** 📱 Dashboard + Grafana (20 د)
- [ ] 🏆 **Boss: المحقق live** → 🏅 **Lab Engineer** 🎓

> كل مهمة: 🎯 الفكرة · 🧩 مثال محسوب · 🔧 دير · ✅ سالا ملي · ❓ سؤال

---

## M1 🗺️ الطريق ديال رقم واحد

### 🎯 الفكرة
تبع **22.4 °C** من الحساس حتى الهاتف:

```mermaid
flowchart LR
    A["🌡️ DHT11<br/>22.4"] --> B["📟 ESP32<br/>lab-node"]
    B -- "Wi-Fi · MQTT" --> C["📮 Mosquitto"]
    C --> D["⚙️ ingest"]
    D --> E["🗄️ PostgreSQL"]
    E --> F["🔌 API"]
    E --> G["📊 Grafana"]
    F --> H["📱 الهاتف"]
```

| المحطة | الدور | مثال من الحياة |
|---|---|---|
| ESP32 | كيقيس وكيصيفط | الفلاح كيجني |
| Mosquitto | كيستقبل ويوزع | السوق |
| ingest | كيتحقق ويرتب | الحارس فـ باب المخزن |
| PostgreSQL | كيخزن | المخزن |
| API / Grafana | كيعرض | الواجهة ديال الحانوت |

✅ **سالا ملي:** تقدر ترسم هاد الطريق بلا ما تشوف.

---

## M2 📮 MQTT: البوسطة

### 🎯 الفكرة
MQTT = **groupes ديال WhatsApp**. كل group عندو اسم (topic).

| الكلمة | المعنى | المثال |
|---|---|---|
| **Topic** | اسم الـ group | `lab/esp32-node-1/telemetry` |
| **Publish** | تصيفط فـ group | ESP32 كيصيفط الحرارة |
| **Subscribe** | تدخل لـ group | ingest كيسمع `lab/#` (كلشي) |
| **Retained** | آخر رسالة كتبقى مثبتة | `online` / `offline` |
| **ACL** | شكون يقدر يكتب فين | كل ESP32 ghir فـ `lab/<الاسم ديالو>/` |

### 🧩 مثال: رسالة وحدة
ESP32 كيصيفط كل **10 s** فـ `lab/esp32-node-1/telemetry`:
```json
{"temp_c":22.4,"humidity":48,"motion_count":3,"rssi":-61,"uptime_s":3600,"free_heap":210000}
```

### ❓ سؤال
`esp32-node-1` حاول يصيفط فـ `lab/esp32-node-2/telemetry`. شنو يوقع؟
<details><summary>الجواب</summary>

**Mosquitto كيرفض** (ACL: `pattern write lab/%u/#` → `%u` = الاسم ديال المستعمل). جهاز مخترق ما يقدرش يتنكر فـ جهاز آخر.
</details>

---

## M3 📦 Docker: الصناديق

### 🎯 الفكرة
كل برنامج فـ **صندوق** (container) فيه كلشي اللي محتاج. ما كيتخلطوش، وكيخدمو بحال بحال فـ PS4 ولا Mac ولا Oracle.

### 🔧 دير (Phase 1، فـ الدار)
```bash
cd platform/server
./init.sh                          # passwords عشوائية → .env
./add-device.sh esp32-node-1       # → القيم لـ secrets.h
docker compose up -d --build
docker compose ps                  # كل الصناديق: running ✅
```
ومن بعد رفع `lab-node` (شوف [README](README.md) → Quick start).

### 🔧 تجسس على البوسطة (مزيان للفهم!)
```bash
source .env
docker compose exec mosquitto mosquitto_sub -u ingest -P "$MQTT_INGEST_PASSWORD" -t 'lab/#' -v
```
كتشوف كل رسالة فـ الحين. ✨

✅ **سالا ملي:** كتشوف رسائل `lab/esp32-node-1/telemetry` كل 10 s.

---

## M4 🗄️ Database: الأرشيف

### 🧩 مثال محسوب: رسالة وحدة → شحال من سطر؟
الرسالة ديال M2 فيها **6 أرقام** → ingest كيفرقها:

| device | metric | value |
|---|---|---|
| esp32-node-1 | temp_c | 22.4 |
| esp32-node-1 | humidity | 48 |
| esp32-node-1 | motion_count | 3 |
| esp32-node-1 | rssi | −61 |
| esp32-node-1 | uptime_s | 3600 |
| esp32-node-1 | free_heap | 210000 |

| الخطوة | الحساب |
|---|---|
| 1. رسائل فـ النهار | 86 400 s ÷ 10 s = **8 640** |
| 2. سطور فـ النهار | 8 640 × 6 = **51 840** |
| 3. فـ 90 يوم | 51 840 × 90 ≈ **4.7 مليون** |

**💡** هادي علاش كاين **retention**: بعد 90 يوم، كل ساعة كتولي سطر واحد (avg/min/max) لكل metric.

### 🔧 دير
```bash
docker compose exec db psql -U lab -d lab -c \
  "SELECT metric, count(*), round(avg(value)::numeric,1) FROM telemetry GROUP BY metric;"
```

### ❓ سؤال
علاش ingest كيرفض `{"temp_c": NaN}`؟
<details><summary>الجواب</summary>

NaN ماشي رقم. إلا دخل لـ DB، كل `avg` كيولي NaN → الرسوم كتخسر. ingest = الحارس: ghir أرقام صحيحة كتدخل.
</details>

✅ **سالا ملي:** الـ query كتعطيك 6 metrics بأرقام.

---

## M5 📱 Dashboard + Grafana

### 🔧 دير
| | فين | شنو كتشوف |
|---|---|---|
| 📱 Dashboard | `http://<IP-ديال-PC>:8000` من الهاتف (نفس Wi-Fi) | الأجهزة، آخر قراءة، رسم |
| 📊 Grafana | `http://127.0.0.1:3000` → **Lab Overview** | كل الرسوم |

Token ديال الـ dashboard = `API_TOKEN` فـ `.env`.

### 🧩 مثال: واش الجهاز online؟
القاعدة: آخر status = `online` **و** آخر رسالة قبل **≤ 60 s**.

| آخر رسالة قبل | status | النتيجة |
|---|---|---|
| 8 s | online | 🟢 online |
| 95 s | online | 🔴 offline (ESP32 تقطع بلا ما يقول) |
| 3 s | offline | 🔴 offline |

### ❓ سؤال
علاش 60 s بالضبط؟
<details><summary>الجواب</summary>

ESP32 كيصيفط كل 10 s → 60 s = **6 رسائل ضاعو** متتابعين. رسالة وحدة ضايعة = عادي (Wi-Fi)، 6 = مشكل حقيقي.
</details>

✅ **سالا ملي:** كتشوف الحرارة ديال الدار فـ الهاتف. 🎉

---

## 🏆 Boss: المحقق live

نفس الـ z-score ديال **L8**، ولكن live فـ الـ API:

```bash
curl -s -H "Authorization: Bearer $API_TOKEN" \
  "http://127.0.0.1:8000/api/anomalies?device=esp32-node-1&metric=temp_c&minutes=60" | python3 -m json.tool
```

| # | المهمة |
|---|---|
| 1 | خلي الجهاز يخدم 30 دقيقة (باش يكون عندو "عادي") |
| 2 | نفخ على DHT11 ولا سخنو بيدك |
| 3 | عاود الـ `curl` على `humidity`: واش بان الحدث؟ |
| 4 | Grafana → **Motion events / hour**: شحال من حركة فـ الدار ليوم؟ |

🎉🎓 **ربحتي 🏅 Lab Engineer!** علّم `[x] L9` فـ [README](../README.md).
عندك دابا **مختبر IoT حقيقي**. اختار الطريق الجاي: [📡 Wireless Quest](../02-wireless-rf/01-nrf24-link/LEARN.md) · ☁️ Oracle (Phase 2) · 🤖 AI.

## 📖 القاموس
| الكلمة | بالدارجة |
|---|---|
| MQTT | بوسطة خفيفة للأجهزة الصغار |
| Broker (Mosquitto) | مكتب البوسطة |
| Topic | العنوان / اسم الـ group |
| Container | صندوق فيه برنامج + كلشي اللي محتاج |
| Retention | شحال كتبقى البيانات قبل ما تتلخص |
| API | باب كتطلب منو البيانات بقواعد |
| Token | المفتاح ديال الباب |

## ⏭️ من بعد
اختار الطريق ديالك فـ [README](../README.md) → "🌳 من بعد".
