# 🎮 L0 Quest: "الورشة واجدة" 🛠️

> قبل ما نربطو حتى خيط: نوجدو الأدوات، نفهمو الخريطة، ونـcompiliw أول كود.
> ما محتاج حتى hardware. ghir PC.

```
 M1 🧰 ──► M2 🗺️ ──► M3 ⚙️ ──► M4 🦺 ──► 🏆 Boss
 الأدوات    الخريطة    أول compile  السلامة    الـ chip ديالك
```

## 🎮 التقدم ديالك
- [ ] **M1** 🧰 نصب الأدوات (15 د)
- [ ] **M2** 🗺️ خريطة المستودع (5 د)
- [ ] **M3** ⚙️ أول compile ونقراو النتيجة (5 د)
- [ ] **M4** 🦺 السلامة (5 د)
- [ ] 🏆 **Boss: شكون هو الـ ESP32 ديالي؟** → 🏅 **Workshop Ready**

> كل مهمة: 🎯 الفكرة · 🧩 مثال محسوب · 🔧 دير · ✅ سالا ملي · ❓ سؤال

---

## M1 🧰 نصب الأدوات

### 🎯 الفكرة
| الأداة | الدور | مثال من الحياة |
|---|---|---|
| **VS Code** | فين كتكتب الكود | الكاهي ديالك |
| **PlatformIO** | كيحول الكود لـ لغة ESP32 وكيرفعو | المترجم + البوسطة |
| **Python** | سكريبتات: تسجيل CSV، تحليل | الحاسبة الذكية |
| **Git** | كيحفظ كل نسخة من الخدمة | ألبوم ديال الصور: ترجع لأي لحظة |

### 🔧 دير
```bash
# 1. VS Code → Extensions → "PlatformIO IDE"
# 2. Python 3 (python3 --version)
git clone https://github.com/ori00fit-tech/physical-ai-lab && cd physical-ai-lab
pip install -r tools/requirements.txt
cp shared/include/secrets.h.example shared/include/secrets.h
```

### ❓ سؤال
علاش `secrets.h` ما كيتحطش فـ Git؟
<details><summary>الجواب</summary>

فيه الـ password ديال Wi-Fi و MQTT. Git = كلشي فيه يقدر يتشاف. `.gitignore` كيمنعو، و `secrets.h.example` هو النموذج بلا أسرار.
</details>

✅ **سالا ملي:** `pio --version` كيجاوب.

---

## M2 🗺️ خريطة المستودع

### 🎯 الفكرة
المستودع = **مدينة**. كل حي عندو خدمة.

| الحي | شنو فيه |
|---|---|
| `00-foundations/` | الكهرباء واللحام (L2، L6) |
| `01-embedded-esp32/` | المشاريع ديال ESP32 (L1، L3، L4، L5، L7) |
| `08-data-science/` | تحليل البيانات (L8) |
| `platform/` | المختبر الكامل: ESP32 → Cloud (L9) |
| `shared/include/` | `pins.h` و `secrets.h`: مشتركين بين كلشي |
| `journal/` | دفتر المختبر ديالك |

### 🔧 دير
حل `shared/include/pins.h` وقلب على `PIN_LED_BUILTIN`.

### ❓ سؤال
بغيتي تبدل الـ pin ديال الـ Buzzer فـ **كل** المشاريع مرة وحدة. فين؟
<details><summary>الجواب</summary>

`shared/include/pins.h` → `PIN_BUZZER`. كل المشاريع كتقرا منو.
</details>

✅ **سالا ملي:** عرفتي `PIN_LED_BUILTIN` = **2**.

---

## M3 ⚙️ أول compile

### 🎯 الفكرة
**Compile** = ترجمة الكود (اللي كنفهموه حنا) لـ أرقام (اللي كيفهمها ESP32). ما محتاجش board.

### 🔧 دير
```bash
pio run -d 01-embedded-esp32/01-blink
```

### 🧩 مثال محسوب: نقراو النتيجة
فـ الآخر غادي تشوف بحال هادا (الأرقام ديالك يقدرو يختالفو شوية):
```
RAM:   [=         ]   7.1% (used 23208 bytes from 327680 bytes)
Flash: [==        ]  21.9% (used 287537 bytes from 1310720 bytes)
========================= [SUCCESS] =========================
```

| الخطوة | الحساب | المعنى |
|---|---|---|
| 1. RAM كاملة | 327680 ÷ 1024 = **320 KB** | الذاكرة اللي كتتمسح ملي تطفي |
| 2. RAM مستعملة | 23208 ÷ 327680 = **7.1%** | المتغيرات ديال Blink |
| 3. Flash كاملة | 1310720 ÷ 1024 = **1280 KB** | فين كيتخزن البرنامج |
| 4. Flash مستعملة | 287537 ÷ 1310720 = **21.9%** | Blink صغير، ولكن Arduino + Wi-Fi core كياخدو بلاصة |

### ❓ سؤال
مشروع استعمل 300000 bytes من RAM. واش غادي يخدم مزيان؟
<details><summary>الجواب</summary>

300000 ÷ 327680 = **91.5%**. خطير: ما بقاتش بلاصة للـ Wi-Fi والـ stack ديال الكود → crashes. فوق ~75% خاصك تنقص.
</details>

✅ **سالا ملي:** `[SUCCESS]`.

---

## M4 🦺 السلامة

### 🔧 دير
اقرا [`SAFETY.md`](../../SAFETY.md) (5 دقايق).

### ❓ 3 أسئلة سريعة
<details><summary>1. GPIO ديال ESP32 كيتحمل 5V؟</summary>

**لا.** Max 3.3V. 5V = pin محروق (شوف L7: voltage divider).
</details>
<details><summary>2. واش نقدر نصيفط بـ CC1101 على أي frequency؟</summary>

**لا.** ghir الترددات المسموحة فـ المغرب (ANRT)، وghir بين أجهزتنا.
</details>
<details><summary>3. الكاوية سخونة 330°C. فين كتحطها ملي ما كتخدمش بيها؟</summary>

ديما فـ **الـ stand** ديالها. عمرها على الطبلة.
</details>

✅ **سالا ملي:** جاوبتي على 3 بلا ما تشوف.

---

## 🏆 Boss: شكون هو الـ ESP32 ديالي؟

خود الـ ESP32 وشوف **الغطا الفضي** (metal can) بـ loupe ولا كاميرا الهاتف.

| شنو تلقى | المعنى |
|---|---|
| `ESP32-WROOM-32` | الكلاسيكي |
| `ESP32-WROOM-32E` | نسخة أحدث (أحسن) |
| `ESP32-WROVER` | فيه PSRAM (GPIO 16/17 مستعملين!) |
| عدد الـ pins (عد جيهة وحدة × 2) | 30 ولا 38 |

عمّر الجواب فـ [`INVENTORY.md`](../../INVENTORY.md) ودير أول commit ديالك:
```bash
git add INVENTORY.md && git commit -m "inventory: ESP32 = WROOM-32, 30 pins"
```

🎉 **ربحتي 🏅 Workshop Ready!** علّم `[x] L0` فـ [README](../../README.md).

## ⏭️ L1
[💡 First Light](../../01-embedded-esp32/01-blink/LEARN.md): أول LED كيشعل.
