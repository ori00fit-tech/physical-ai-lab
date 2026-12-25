#!/usr/bin/env bash
# add-device.sh <device-id> — كيزيد جهاز لـ MQTT وكيعطيك القيم ديال secrets.h
set -euo pipefail
cd "$(dirname "$0")"

DEV="${1:?usage: ./add-device.sh <device-id>  (مثلاً esp32-node-1)}"
if ! [[ "$DEV" =~ ^[a-z0-9-]{3,32}$ ]]; then
  echo "❌ device-id: حروف صغار، أرقام، '-' (3–32)"; exit 1
fi
# "ingest" عندو read على lab/# كامل فـ الـ ACL → جهاز بهاد الاسم يقدر يقرا كلشي
# (ويبدل password ديال الخدمة). ممنوع.
if [ "$DEV" = "ingest" ]; then
  echo "❌ 'ingest' محجوز للخدمة. ختار اسم آخر."; exit 1
fi
[ -f mosquitto/config/passwd ] || { echo "❌ دير ./init.sh الأول"; exit 1; }

PASS=$(openssl rand -hex 12)
docker run --rm -v "$PWD/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2 \
  sh -c "mosquitto_passwd -b /mosquitto/config/passwd '$DEV' '$PASS' \
         && chown mosquitto:mosquitto /mosquitto/config/passwd \
         && chmod 0700 /mosquitto/config/passwd"

# Mosquitto كيعاود يقرا passwd بلا restart كامل.
# ⚠️ ماشي "docker compose kill -s SIGHUP": Docker كيعلم الـ container "manually stopped"
#    → من بعد reboot ديال الـ VPS، mosquitto ما كيرجعش (restart: unless-stopped). تجرب ف v0.7.1.
docker compose exec -T mosquitto kill -HUP 1 >/dev/null 2>&1 || true

cat <<EOF
✅ '$DEV' تزاد. حط هادشي فـ shared/include/secrets.h:

#define DEVICE_ID      "$DEV"
#define MQTT_USER      "$DEV"
#define MQTT_PASSWORD  "$PASS"

(هاد password ما كيتسجلش فحتى بلاصة أخرى — نسخو دابا)
EOF
