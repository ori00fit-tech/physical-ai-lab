# 02 — 🤖 Lab Report: المساعد اللي كيشرح شنو وقع

> **الحالة:** 🟡 IMPLEMENTED (23 tests + Docker: API → تقرير → ntfy). يولي ✅ TESTED ملي يشرح أول حدث **حقيقي** من الأجهزة ديالك.

## 🎯 الفكرة
Grafana كيورّيك **الخطوط**. هاد المساعد كيقولك **القصة**:

```mermaid
flowchart LR
    A["📊 /api/anomalies<br/>z-score"] --> B["🧩 episodes<br/>فترات غريبة"]
    B --> C["📏 قواعد<br/>كتربط الأحداث"]
    C --> D["📝 report.md<br/>بالدارجة"]
    C --> E["📱 ntfy<br/>تنبيه جديد ghir"]
    D -. اختياري .-> F["🧠 Ollama<br/>ملخص قصير"]
```

| الخطوة | شنو كتدير | مثال |
|---|---|---|
| 1. الوقائع | نقط غريبة (z ≥ 3) فـ الاتجاه الخايب ghir | loss **طلع** = مشكل · loss **هبط** = ماشي مشكل |
| 2. Episodes | نقط قراب من بعضياتهم (< 5 د) = فترة وحدة | 9 نقط بين 22:04 و 22:08 → episode واحد |
| 3. القواعد | episodes فـ نفس الوقت → سبب مشترك | NRF24 loss ⬆ + Wi-Fi ⬇ + CC1101 عادي → **تشويش فـ 2.4 GHz** |
| 4. التنبيه | ghir 🟡/🔴 الجداد (ما كيتعاودش) | `alerted.json` كيتفكر |

## 🧪 مثال حقيقي (من التجربة فـ Docker بـ بيانات مصنوعة)
```
- 🟡 تشويش فـ 2.4 GHz · nrf-ping · 22:04–22:08
  NRF24 loss طلع حتى 27% و Wi-Fi طاح لـ -67 dBm فـ نفس الوقت.
  CC1101 (433 MHz) ما تأثرش → المصدر غالباً فـ 2.4 GHz (micro-ondes، Wi-Fi، Bluetooth).
- 🟡 CC1101: الإشارة ضعافت · cc-observer · 19:44–20:08
  RSSI طاح لـ -86 dBm. الضجيج باقي عادي → السبب غالباً المسافة، حاجز، ولا الهوائي (ماشي تشويش).
```
(البيانات مصنوعة: micro-ondes فـ 22:04، والـ observer تحرك ورا حيط فـ 19:44. المساعد لقاهم بوحدو.)

## 📏 القواعد
| إلا… | فـ نفس الوقت… | الشرح |
|---|---|---|
| NRF24 loss ⬆ | Wi-Fi signal ⬇، و CC1101 عادي | تشويش فـ 2.4 GHz |
| NRF24 loss ⬆ | CC1101 loss ⬆ | مشكل فـ المكان (حاجز، تغذية، تحركو) |
| NRF24 loss ⬆ | والو | رابط NRF24 ضعيف (capacitor، PA، channel) |
| CC1101 RSSI ⬇ | noise عادي | مسافة / حاجز / هوائي |
| CC1101 RSSI ⬇ | noise ⬆ | تشويش فـ 433 MHz |
| الحرارة / الرطوبة قفزات | — | باب؟ شمس؟ نفخ؟ |
| جهاز ما صيفطش > 60 s | — | 🟡 · > 30 د = 🔴 |

**ما كيحكمش بلا دليل:**
| الحالة | شنو كيدير |
|---|---|
| قياس فيه < 30 نقطة فـ الـ window | ما كيحكمش عليه، كيذكرو فـ "⚖️ حدود التحليل" |
| نقطة غريبة وحدة | 🔵 info ghir: "ممكن صدفة" (بلا تنبيه) |
| "CC1101 ما تأثرش" | كيتقال ghir إلا كانت بيانات CC1101 كافية فـ نفس الوقت |
| كل تقرير | كيبدا الشرح بـ "غالباً" وكيقول: هادو فرضيات، ماشي حقائق |

**علاش قواعد وماشي LLM؟** القواعد **كتشرح علاش** وكتخدم فـ أي جهاز (بلا GPU). الـ LLM (Ollama) **اختياري**: كيعاود يصيغ الوقائع فـ 3 جمل، وما عندو الحق يزيد والو. ملي يختالف، الوقائع هي الصح.

## ▶️ التشغيل

### يدوياً (PC / PS4)
```bash
export API_TOKEN=$(grep ^API_TOKEN platform/server/.env | cut -d= -f2)
python 04-ai-hybrid/02-lab-report/report.py --minutes 360       # → report.md
python 04-ai-hybrid/02-lab-report/report.py --ollama http://127.0.0.1:11434 --model llama3.2:3b
```
Python standard library ghir: بلا `pip install`.

### أوتوماتيكي + الهاتف (profile `alerts`)
```bash
cd platform/server
./init.sh                                   # كيزيد NTFY_TOPIC (عشوائي) و NTFY_BIND لـ .env
sed -i 's/^NTFY_BIND=.*/NTFY_BIND=192.168.1.X/' .env      # فالدار · Oracle: 10.13.13.1
docker compose --profile alerts up -d
```
| فـ الهاتف | |
|---|---|
| App | **ntfy** (Android / iOS) |
| Server | `http://192.168.1.X:8090` (ولا `http://10.13.13.1:8090` عبر WireGuard) |
| Topic | `grep NTFY_TOPIC platform/server/.env` |

كل 10 دقايق: تقرير جديد فـ `/data/report.md` (volume `report-data`) + تنبيه إلا كاين مشكل **جديد**.

### Ollama (اختياري)
```bash
echo "OLLAMA_URL=http://<IP-ديال-PS4>:11434" >> platform/server/.env
docker compose --profile alerts up -d lab-report
```

## 🔒 الأمان
- الـ API: token (read-only). التقرير ما كيكتب حتى حاجة فـ DB.
- ntfy: **self-hosted**، على `127.0.0.1` بالـ default. الـ topic عشوائي (32 حرف) = بحال password. ما تحطوش على الإنترنت بلا WireGuard.
- التنبيهات فيها ghir أرقام المختبر (بلا Wi-Fi SSID ولا MAC ديال حد).

## ✅ تجارب القبول
| # | التجربة | المتوقع |
|---|---|---|
| 1 | NRF24 + Wi-Fi observatory خدامين، شعل الـ micro-ondes 2 دقايق | 🟡 "تشويش فـ 2.4 GHz" فـ التقرير + تنبيه فـ الهاتف |
| 2 | حيد الضو على nrf-ping 35 دقيقة | 🔴 "nrf-ping ما كيصيفطش" |
| 3 | عاود نفس الـ run | ما كاين حتى تنبيه جديد (بلا تكرار) |
| 4 | قارن الشرح مع اللي وقع بصح | كتبو فـ journal: واش المساعد صاب؟ |

## 🧪 Tests
```bash
python -m pytest -q 04-ai-hybrid/02-lab-report
```
