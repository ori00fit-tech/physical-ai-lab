#!/usr/bin/env bash
# backup.sh — pg_dump ديال DB → backups/lab-YYYYmmdd-HHMMSS.sql.gz  (كيخلي آخر KEEP_DAYS يوم)
#
#   ./backup.sh                 backup دابا
#   ./backup.sh --restore FILE  رجّع backup (⚠️ كيمسح البيانات الحالية)
#
# Cron (كل نهار 03:17):
#   17 3 * * * cd /home/ubuntu/physical-ai-lab/platform/server && ./backup.sh >> backups/backup.log 2>&1
#
# ⚠️ Backup فنفس الـ VPS ماشي backup. نسخو لبلاصة أخرى:  scp ubuntu@<VPS>:…/backups/*.gz ~/lab-backups/
set -euo pipefail
cd "$(dirname "$0")"
KEEP_DAYS="${KEEP_DAYS:-14}"
DIR=backups
mkdir -p "$DIR"
chmod 700 "$DIR"

if [ "${1:-}" = "--restore" ]; then
  FILE="${2:?usage: ./backup.sh --restore backups/lab-….sql.gz}"
  [ -f "$FILE" ] || { echo "❌ $FILE ما كاينش"; exit 1; }
  read -r -p "⚠️ غادي نمسح DB 'lab' ونرجع $FILE. كتب yes: " ok
  [ "$ok" = "yes" ] || { echo "تلغى."; exit 1; }
  docker compose stop ingest api grafana
  docker compose exec -T db psql -v ON_ERROR_STOP=1 -q -U lab -d postgres \
    -c "DROP DATABASE IF EXISTS lab WITH (FORCE)" -c "CREATE DATABASE lab OWNER lab"
  gunzip -c "$FILE" | docker compose exec -T db psql -v ON_ERROR_STOP=1 -q -U lab -d lab
  docker compose start ingest api grafana
  echo "✅ رجع من $FILE"
  exit 0
fi

OUT="$DIR/lab-$(date +%Y%m%d-%H%M%S).sql.gz"
umask 077
docker compose exec -T db pg_dump -U lab -d lab --no-owner | gzip -9 > "$OUT.tmp"
# backup فارغ = فشل (مثلاً container طافي)
[ "$(gunzip -c "$OUT.tmp" | head -c 100 | wc -c)" -gt 0 ] || { rm -f "$OUT.tmp"; echo "❌ dump فارغ"; exit 1; }
mv "$OUT.tmp" "$OUT"
find "$DIR" -name 'lab-*.sql.gz' -mtime +"$KEEP_DAYS" -delete
echo "✅ $(date -Is) $OUT ($(du -h "$OUT" | cut -f1))"
