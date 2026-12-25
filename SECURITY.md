# 🔐 Security Policy

## Reporting a vulnerability / التبليغ على ثغرة
**Please do not open a public issue.** Use GitHub → **Security → Report a vulnerability** (private advisory) on this repository.
Include: affected file/service, steps to reproduce, impact. Expect a reply within 7 days (personal project, best-effort).

**ما تحلش issue عمومي.** استعمل GitHub → **Security → Report a vulnerability**. كتب: الملف/الخدمة، الخطوات، الخطر.

## Scope
| ✅ In scope | ❌ Out of scope |
|---|---|
| `platform/server/*` (MQTT ACL, ingest, API auth, Docker config, scripts) | Your own deployment's `.env` / passwords |
| Firmware secrets handling (`shared/include/`, `secrets.h`) | Third-party images (Mosquitto, Postgres, Grafana, ntfy) — report upstream |
| Privacy leaks in wireless projects (SSID/MAC stored or published) | Attacks on networks/devices you don't own |

## 🔑 Secrets rules / قواعد الأسرار
| القاعدة | كيفاش |
|---|---|
| ما كيدخلوش لـ Git | `secrets.h`، `.env`، `mosquitto/config/passwd` فـ `.gitignore` · configs ديال WireGuard كيبقاو فـ `/etc/wireguard` على الـ VPS |
| عشوائيين | `init.sh` (openssl rand) · `add-device.sh` لكل جهاز |
| واحد لكل جهاز | MQTT user = device id، ACL `lab/%u/#` |
| ملي يتسرب واحد | بدلو فـ `.env` / `add-device.sh <id>` من جديد، وعاود flash |

ملي تلقى secret فـ commit قديم: **بدلو أولاً** (rotate)، من بعد نقي الـ history.

## Defaults
- كل الخدمات على `127.0.0.1`. الوصول من برا: SSH tunnel ولا WireGuard.
- API read-only (DB user `api_reader`) + Bearer token (fail-closed).
- ntfy topic عشوائي. ما كاين حتى port مفتوح للإنترنت بالـ default.

شوف حتى [`SAFETY.md`](SAFETY.md) (السلامة الكهربائية والقانون ديال RF).
