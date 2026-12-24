# 01 — First Dataset 📈

> 🎮 **كتعلم؟** بدا بـ [**LEARN.md**](LEARN.md): Quest ديال L8 (أمثلة محسوبة، تجارب "توقع ← قيس"، أسئلة، شارة 🏅).

**الحالة:** `IMPLEMENTED` (tests) · **الوقت:** ~30 دقيقة · **يعتمد على:** `01-embedded-esp32/02-dht11-oled`

## الفكرة
ESP32 كيعطيك أرقام. هاد السكريبت كيحولهم لـ **أجوبة**:

| السؤال | شنو كيعطيك |
|---|---|
| شحال من قراءة؟ min / max / المتوسط؟ | 📊 ملخص |
| واش التسجيل تقطع؟ | ⏸️ Gaps (الخط كيتقطع فـ الرسم) |
| واش الحساس غلط شي مرة؟ | 🚨 Outliers (z-score) |
| كيفاش كتبان؟ | 🖼️ PNG لكل عمود |

## تشغيل
```bash
pip install -r 08-data-science/01-first-dataset/requirements.txt

# 1. جرب بلا ESP32 (بيانات مصنوعة فيها 3 أخطاء و gap)
python 08-data-science/01-first-dataset/analyze.py --demo

# 2. البيانات ديالك
python tools/serial_logger.py --port /dev/ttyUSB0 --name dht11 --minutes 60
python 08-data-science/01-first-dataset/analyze.py data/raw/<…>_dht11.csv
```

## z-score فـ سطرين
- `z = (القيمة − المتوسط) / std` → شحال من "خطوة" بعيدة على العادي.
- `|z| ≥ 3` = نادرة بزاف → غالباً خطأ ولا حدث حقيقي (باب تحل؟).

## تحديات
- [ ] سجل ساعة DHT11، ونفخ على الحساس مرة وحدة. واش بانت كـ outlier؟
- [ ] بدّل `--z 2`. شحال من outlier زادو؟ واش كلهم أخطاء؟
- [ ] حيد الكابل 1 دقيقة وسط التسجيل → واش `Gaps` لقاه؟
- [ ] 🏆 نفس الشي على `distance_cm` ديال HC-SR04: `--column distance_cm`

## من بعد
نفس الفكرة (z-score) خدامة live فـ المنصة: `GET /api/anomalies` (`platform/README.md`).
