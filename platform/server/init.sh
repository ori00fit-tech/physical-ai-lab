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
API_DB_PASSWORD=$(rand)
API_TOKEN=$(rand)
MQTT_BIND=127.0.0.1
API_BIND=127.0.0.1
NTFY_BIND=127.0.0.1
NTFY_TOPIC=lab-$(rand)
EOF
  echo "✅ .env تصاوب (chmod 600, ما كيطلعش لـ Git)"
fi

# Upgrade من v0.3: كنزيدو المتغيرات الجداد بلا ما نمسو القدام
for var in API_DB_PASSWORD API_TOKEN; do
  if ! grep -q "^$var=" .env; then
    echo "$var=$(rand)" >> .env
    echo "➕ $var تزاد لـ .env — شوف platform/README.md → Upgrade v0.3 → v0.4"
  fi
done
grep -q '^API_BIND=' .env || echo "API_BIND=127.0.0.1" >> .env
# v0.7: تنبيهات الهاتف (profile alerts). الـ topic عشوائي = بحال password.
grep -q '^NTFY_BIND=' .env || echo "NTFY_BIND=127.0.0.1" >> .env
grep -q '^NTFY_TOPIC=' .env || echo "NTFY_TOPIC=lab-$(rand)" >> .env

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
echo "  Dashboard:              http://127.0.0.1:8000  (token: grep API_TOKEN .env)"
