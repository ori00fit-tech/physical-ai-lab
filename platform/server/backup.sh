#!/usr/bin/env bash
# backup.sh — pg_dump ديال DB → backups/lab-YYYYmmdd-HHMMSS.sql.gz  (كيخلي آخر KEEP_DAYS يوم)
#
#   ./backup.sh                 backup دابا
#   ./backup.sh --restore FILE  رجّع backup (⚠️ كيمسح البيانات الحالية)
#   ./backup.sh --verify [FILE] جرّب restore فـ DB مؤقتة (lab_verify) بلا ما تمس lab
#
# كل backup كيتـverifa أوتوماتيكياً (VERIFY=0 باش تحيدها).
# القرص > DISK_WARN_PCT% (default 80) → ⚠️ فـ log.
#
# Cron (كل نهار 03:17):
#   17 3 * * * cd /home/ubuntu/physical-ai-lab/platform/server && ./backup.sh >> backups/backup.log 2>&1
#
# ⚠️ Backup فنفس الـ VPS ماشي backup. نسخو لبلاصة أخرى:  scp ubuntu@<VPS>:…/backups/*.gz ~/lab-backups/
set -euo pipefail
cd "$(dirname "$0")"
KEEP_DAYS="${KEEP_DAYS:-14}"
VERIFY="${VERIFY:-1}"
DISK_WARN_PCT="${DISK_WARN_PCT:-80}"
DIR=backups
mkdir -p "$DIR"
chmod 700 "$DIR"

psql_db() { docker compose exec -T -e PGOPTIONS="-c client_min_messages=warning" db psql -v ON_ERROR_STOP=1 -q -U lab "$@"; }

# Restore فـ DB مؤقتة + كنعدو الصفوف. Backup ما تجربش = backup ما كاينش.
verify() {
  local file="$1"
  psql_db -d postgres -c "DROP DATABASE IF EXISTS lab_verify WITH (FORCE)" -c "CREATE DATABASE lab_verify OWNER lab"
  if ! gunzip -c "$file" | psql_db -d lab_verify > /dev/null; then
    psql_db -d postgres -c "DROP DATABASE IF EXISTS lab_verify WITH (FORCE)"
    echo "❌ verify: restore ديال $file فشل"; return 1
  fi
  local counts
  counts=$(psql_db -d lab_verify -tA -F' ' -c \
    "SELECT 'telemetry=' || (SELECT count(*) FROM telemetry) || ' events=' || (SELECT count(*) FROM events)
            || ' devices=' || (SELECT count(*) FROM devices)")
  psql_db -d postgres -c "DROP DATABASE lab_verify WITH (FORCE)"
  echo "✅ verify: $file → $counts"
}

disk_check() {
  local pct
  pct=$(df -P . | awk 'NR==2 {gsub("%", "", $5); print $5}')
  if [ "$pct" -ge "$DISK_WARN_PCT" ]; then
    echo "⚠️ القرص عامر ${pct}% (≥ ${DISK_WARN_PCT}%) — نقص RETENTION_DAYS ولا KEEP_DAYS، ولا كبّر القرص" >&2
  fi
}

if [ "${1:-}" = "--verify" ]; then
  FILE="${2:-$(find "$DIR" -name 'lab-*.sql.gz' | sort | tail -1)}"
  if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then
    echo "❌ ما لقيت حتى backup"; exit 1
  fi
  verify "$FILE"
  exit 0
fi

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
echo "✅ $(date -Is) $OUT ($(du -h "$OUT" | cut -f1))"
if [ "$VERIFY" = "1" ]; then
  verify "$OUT" || { mv "$OUT" "$OUT.BROKEN"; exit 1; }
fi
# كنمسحو القدام ghir من بعد ما الجديد تـverifa
find "$DIR" -name 'lab-*.sql.gz' -mtime +"$KEEP_DAYS" -delete
disk_check
