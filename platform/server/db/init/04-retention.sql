-- PHYSICAL AI LAB — schema v0.5: retention + أرشيف ساعي
-- البيانات الخام القديمة (> RETENTION_DAYS) كتتلخص هنا قبل ما تتمسح:
-- ساعة واحدة = سطر واحد لكل device/metric → صغير بزاف، كيتخلا ديما.
CREATE TABLE IF NOT EXISTS telemetry_hourly (
    hour    TIMESTAMPTZ NOT NULL,
    device  TEXT NOT NULL,
    metric  TEXT NOT NULL,
    n       INTEGER NOT NULL,
    avg     DOUBLE PRECISION NOT NULL,
    min     DOUBLE PRECISION NOT NULL,
    max     DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (hour, device, metric)
);

-- باش المسح بـ time يكون سريع
CREATE INDEX IF NOT EXISTS telemetry_time ON telemetry (time);
CREATE INDEX IF NOT EXISTS events_time ON events (time);

-- Readers (Grafana / API) كيقراو حتى هاد الجدول.
-- Volume جديد: ALTER DEFAULT PRIVILEGES ديال 02/03 كيغطيوه. Volume قديم: هادو.
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grafana_reader') THEN
    GRANT SELECT ON telemetry_hourly TO grafana_reader;
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'api_reader') THEN
    GRANT SELECT ON telemetry_hourly TO api_reader;
  END IF;
END $$;
