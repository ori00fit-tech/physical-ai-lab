-- PHYSICAL AI LAB — schema v0.3
CREATE TABLE IF NOT EXISTS devices (
    device     TEXT PRIMARY KEY,
    status     TEXT NOT NULL DEFAULT 'unknown',
    last_seen  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Narrow format: metric جديد = ما كنبدلوش الجدول
CREATE TABLE IF NOT EXISTS telemetry (
    time    TIMESTAMPTZ NOT NULL DEFAULT now(),
    device  TEXT NOT NULL,
    metric  TEXT NOT NULL,
    value   DOUBLE PRECISION NOT NULL
);
CREATE INDEX IF NOT EXISTS telemetry_device_metric_time
    ON telemetry (device, metric, time DESC);

CREATE TABLE IF NOT EXISTS events (
    time    TIMESTAMPTZ NOT NULL DEFAULT now(),
    device  TEXT NOT NULL,
    type    TEXT NOT NULL,
    data    JSONB
);
CREATE INDEX IF NOT EXISTS events_device_time ON events (device, time DESC);
