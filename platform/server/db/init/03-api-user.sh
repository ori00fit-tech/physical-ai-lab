#!/bin/sh
# API كيقرا غير (read-only) — نفس الفكرة ديال grafana_reader.
# ⚠️ كيخدم غير فأول تشغيل ديال volume جديد. Volume قديم؟ شوف platform/README.md → "Upgrade v0.3 → v0.4".
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<SQL
CREATE ROLE api_reader LOGIN PASSWORD '${API_DB_PASSWORD}';
GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO api_reader;
GRANT USAGE ON SCHEMA public TO api_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO api_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO api_reader;
SQL
