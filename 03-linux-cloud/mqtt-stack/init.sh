#!/usr/bin/env bash
# init.sh — كيوجد passwd + المجلدات قبل أول تشغيل.
# Usage: ./init.sh [username]   (default: lab)
set -euo pipefail
cd "$(dirname "$0")"
USER_NAME="${1:-lab}"

mkdir -p mosquitto/data mosquitto/log
if [ -f mosquitto/config/passwd ]; then
  echo "passwd موجود. لزيادة user: docker compose run --rm mosquitto mosquitto_passwd /mosquitto/config/passwd <user>"
  exit 0
fi

echo "▶ Password ديال '$USER_NAME':"
docker compose run --rm mosquitto mosquitto_passwd -c /mosquitto/config/passwd "$USER_NAME"
docker compose run --rm mosquitto sh -c "chown mosquitto:mosquitto /mosquitto/config/passwd && chmod 0700 /mosquitto/config/passwd"
echo "✅ passwd تصاوب (ما كيطلعش لـ Git). دابا: docker compose up -d"
