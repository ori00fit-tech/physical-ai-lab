# 📊 Status Levels

كل مشروع عندو مستوى واحد. ما نطلعوش لمستوى حتى يكون الدليل موجود.

| المستوى | المعنى | الدليل المطلوب |
|---|---|---|
| `PLANNED` | فكرة فـ checklist | — |
| `IMPLEMENTED` | الكود/config مكتوب | CI ✅ (للـ firmware) |
| `TESTED` | خدم على hardware حقيقي | سطر فـ `journal/` + experiment فيه أرقام |
| `VERIFIED` | نتيجة قابلة للتكرار | صورة/فيديو/CSV/screenshot فـ experiment |

## قواعد
- تجربة فشلات = كتبها (`🔴 فشل` فـ template) — ما كتمسحش.
- Commit واضح لكل تغيير: `esp32: blink TESTED on WROOM-32`.
- كل تغيير كبير = branch + Pull Request.
