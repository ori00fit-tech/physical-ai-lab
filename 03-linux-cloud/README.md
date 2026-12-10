# Linux & Cloud

**المعدات:** Oracle VPS ARM64 · PS4 CachyOS

| # | Project | الحالة |
|---|---|---|
| 01 | SSH keys + firewall (iptables) + fail2ban → `platform/server/vps/setup-oracle.sh` | `IMPLEMENTED` (ما تجربش) |
| 02 | Docker + Compose | ⬜ |
| 03 | Mosquitto MQTT → تنقل لـ `platform/server/` | ✅ |
| 04 | PostgreSQL → `platform/server/db/` | `IMPLEMENTED` |
| 05 | FastAPI backend → `platform/server/api/` | `IMPLEMENTED` |
| 06 | Caddy reverse proxy | ⬜ |
| 07 | Backups automation → `platform/server/backup.sh` | `IMPLEMENTED` |
| 08 | Grafana → `platform/server/grafana/` · Prometheus ⬜ | 🟡 |
| 09 | Private Git server | ⬜ |



> كل مشروع جديد: `mkdir 03-linux-cloud/NN-name` + نسخة من `docs/templates/experiment.md`.

> **علاش ماشي UFW؟** Oracle Ubuntu جاي بـ قواعد iptables (REJECT كلشي غير 22). UFW فوقهم كيخلط القواعد،
> و Docker كيدوز UFW أصلاً. القاعدة: الخدمات على `127.0.0.1` / `10.13.13.1`، والـ port الوحيد المحلول = WireGuard (UDP 51820).
