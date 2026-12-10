# MQTT Stack → تنقل لـ `platform/server/`

هاد الـ stack القديم (Mosquitto بوحدو، بلا ACL) تمسح فـ v0.4.
**دابا كلشي فـ [`platform/server/`](../../platform/server/)**: Mosquitto + ACL لكل جهاز + PostgreSQL + ingest + API + Grafana.

## علاش؟
| القديم (`mqtt-stack`) | الجديد (`platform/server`) |
|---|---|
| user واحد `lab` لكل الأجهزة | user لكل جهاز (`add-device.sh`) |
| بلا ACL: أي جهاز يكتب فأي topic | ACL: جهاز يكتب غير فـ `lab/<id>/#` |
| البيانات ما كتتسجلش | `ingest` → PostgreSQL → Grafana / API |

## Test (نفس الأوامر، فـ `platform/server`)
```bash
cd platform/server && ./init.sh && ./add-device.sh test-node && docker compose up -d --build
docker compose exec mosquitto mosquitto_pub -u test-node -P <pass> -t lab/test-node/telemetry -m '{"temp_c":22.5}'
```

## الوصول من ESP32 (ما تبدلش)
| الخيار | الأمان | متى |
|---|---|---|
| `127.0.0.1` (default) | 🟢 | Tests على نفس الجهاز |
| `MQTT_BIND=<LAN-IP>` | 🟡 | Server فالدار (Phase 1) |
| WireGuard → `10.13.13.1` | 🟢 | Oracle VPS (Phase 2) — `platform/server/vps/wireguard.sh` |
| `0.0.0.0` / `1883:1883` | 🔴 | **أبداً** على VPS — Docker كيدوز UFW/iptables |
| TLS `8883` | 🟢 | Phase 3 |
