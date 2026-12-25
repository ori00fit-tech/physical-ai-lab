#!/usr/bin/env bash
# mqtt_check.sh <device-id> <device-password> — كيجرب الأمان ديال Mosquitto (من داخل الـ container).
#
#   ✅ جهاز بـ password صحيح كيكتب فـ lab/<id>/…
#   ❌ بلا user (anonymous) → مرفوض
#   ❌ password غالط → مرفوض
#   ❌ الجهاز كيكتب فـ lab/<جهاز-آخر>/… → الـ broker كيلوحها (ACL)
#   ❌ الجهاز كيقرا lab/# → ما كيوصلو والو (ACL)
#
# كيستعمل topic خاص: lab/<id>/diag (ingest كيتجاهلو: ماشي telemetry/event/status).
set -euo pipefail
cd "$(dirname "$0")"

DEV="${1:?usage: ./mqtt_check.sh <device-id> <device-password>}"
PASS="${2:?usage: ./mqtt_check.sh <device-id> <device-password>}"
# shellcheck disable=SC1091
. ./.env

dc() { docker compose exec -T mosquitto "$@"; }
FAIL=0
ok()  { echo "  ✅ $1"; }
bad() { echo "  ❌ $1"; FAIL=1; }

# كيسمع (ingest عندو read على lab/#) وكيرجع اللي وصل
listen() {  # listen <topic> <seconds>
  dc timeout "$2" mosquitto_sub -u ingest -P "$MQTT_INGEST_PASSWORD" -t "$1" -v 2>/dev/null || true
}

echo "🔐 MQTT check: $DEV"

# 1. الجهاز الصحيح
OUT=$( { listen "lab/$DEV/diag" 4 & sleep 1.5
         dc mosquitto_pub -u "$DEV" -P "$PASS" -t "lab/$DEV/diag" -m ok-1 2>&1 || echo "PUB-ERR"; wait; } )
if grep -q "ok-1" <<<"$OUT"; then ok "$DEV كيكتب فـ lab/$DEV/…"; else bad "$DEV ما قدرش يكتب (password؟ ./add-device.sh $DEV)"; fi

# 2. anonymous
if dc mosquitto_pub -t "lab/$DEV/diag" -m anon -q 1 >/dev/null 2>&1; then
  bad "anonymous تقبل!"; else ok "anonymous مرفوض"; fi

# 3. password غالط
if dc mosquitto_pub -u "$DEV" -P "wrong-$RANDOM" -t "lab/$DEV/diag" -m bad -q 1 >/dev/null 2>&1; then
  bad "password غالط تقبل!"; else ok "password غالط مرفوض"; fi

# 4. الكتابة باسم جهاز آخر (Mosquitto كيقبل الـ connect ولكن كيلوح الرسالة)
OTHER="acl-test-other"
OUT=$( { listen "lab/$OTHER/diag" 4 & sleep 1.5
         dc mosquitto_pub -u "$DEV" -P "$PASS" -t "lab/$OTHER/diag" -m spoof 2>&1 || true; wait; } )
if grep -q "spoof" <<<"$OUT"; then bad "$DEV قدر يكتب باسم $OTHER!"; else ok "الكتابة فـ lab/$OTHER/… تلوحات (ACL)"; fi

# 5. القراءة: الجهاز ما عندوش read
OUT=$( { dc timeout 4 mosquitto_sub -u "$DEV" -P "$PASS" -t "lab/$DEV/diag" -v 2>/dev/null || true; } & sleep 1.5
       dc mosquitto_pub -u "$DEV" -P "$PASS" -t "lab/$DEV/diag" -m read-test >/dev/null 2>&1 || true; wait )
if grep -q "read-test" <<<"$OUT"; then bad "$DEV كيقرا lab/# (ACL ما فيهاش read)"; else ok "$DEV ما كيقراش (write ghir)"; fi

if [ "$FAIL" = 0 ]; then
  echo "✅ MQTT: كلشي مزيان"
else
  echo "❌ MQTT: شوف لفوق"
  exit 1
fi
