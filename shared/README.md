# shared/ — كود مشترك

| الملف | الدور |
|---|---|
| `include/pins.h` | Pin map واحد لكل المشاريع |
| `include/secrets.h.example` | قالب Wi-Fi / MQTT (نسخو لـ `secrets.h`) |

## كيفاش مشروع كيستعملهم؟
فـ `platformio.ini`:
```ini
build_flags = -I../../shared/include
```
وفـ الكود:
```cpp
#include "pins.h"
```

## secrets.h
```bash
cp shared/include/secrets.h.example shared/include/secrets.h
```
| ✅ | ❌ |
|---|---|
| `secrets.h` عندك local | تـcommit `secrets.h` |
| `secrets.h.example` فـ Git | تكتب password مباشرة فالكود |
