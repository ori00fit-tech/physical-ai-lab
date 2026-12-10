# MQTT Stack (الشهر 3)

```bash
cd 03-linux-cloud/mqtt-stack
docker compose run --rm mosquitto mosquitto_passwd -c /mosquitto/config/passwd lab
docker compose up -d
```

| Test | الأمر |
|---|---|
| Subscribe | `mosquitto_sub -h <IP> -u lab -P <pass> -t 'lab/#' -v` |
| Publish | `mosquitto_pub -h <IP> -u lab -P <pass> -t lab/test -m hello` |

⚠️ ما تحلش 1883 للإنترنت. TLS (8883) فالشهر 5.
