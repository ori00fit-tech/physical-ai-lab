#!/usr/bin/env bash
# init.sh — مرة وحدة: كيصاوب .env بـ passwords عشوائية + passwd ديال MQTT (user: ingest).
# الأجهزة كتزاد من بعد بـ ./add-device.sh
set -euo pipefail
cd "$(dirname "$0")"

rand() { openssl rand -hex 16; }

if [ -f .env ]; then
  echo ".env موجود — ما غاديش نبدلو. (مسحو يدوياً إلا بغيتي تعاود من الصفر)"
else
  umask 077
  cat > .env <<EOF
POSTGRES_PASSWORD=$(rand)
GRAFANA_DB_PASSWORD=$(rand)
GRAFANA_ADMIN_PASSWORD=$(rand)
MQTT_INGEST_PASSWORD=$(rand)
MQTT_BIND=127.0.0.1
EOF
  echo "✅ .env تصاوب (chmod 600, ما كيطلعش لـ Git)"
fi

# shellcheck disable=SC1091
. ./.env
PASSWD=mosquitto/config/passwd
if [ ! -f "$PASSWD" ]; then
  docker run --rm -v "$PWD/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2 \
    sh -c "mosquitto_passwd -c -b /mosquitto/config/passwd ingest '$MQTT_INGEST_PASSWORD' \
           && chown mosquitto:mosquitto /mosquitto/config/passwd \
           && chmod 0700 /mosquitto/config/passwd"
  echo "✅ MQTT user 'ingest' تزاد"
fi

echo
echo "التالي:"
echo "  ./add-device.sh esp32-node-1"
echo "  docker compose up -d --build"
echo "  Grafana admin password: grep GRAFANA_ADMIN .env"
