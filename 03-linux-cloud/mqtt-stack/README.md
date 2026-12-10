# MQTT Stack

**الحالة:** `IMPLEMENTED` (config موجود، ما تجربش على VPS)

## أول تشغيل
```bash
cd 03-linux-cloud/mqtt-stack
./init.sh lab          # كيصاوب passwd (مرة وحدة)
docker compose up -d
docker compose logs -f
```

## Test (من نفس الجهاز)
```bash
mosquitto_sub -h 127.0.0.1 -u lab -P <pass> -t 'lab/#' -v
mosquitto_pub -h 127.0.0.1 -u lab -P <pass> -t lab/test -m hello
```

## الوصول من ESP32
| الخيار | الأمان | متى |
|---|---|---|
| `127.0.0.1:1883` (default) | 🟢 | Tests على نفس الجهاز |
| `<LAN-IP>:1883:1883` | 🟡 | Broker على PS4 فالدار |
| WireGuard → `10.x.x.x:1883` | 🟢 | Oracle VPS ← ESP32 |
| `1883:1883` (مفتوح) | 🔴 | **أبداً** على VPS |
| TLS `8883` | 🟢 | الشهر 5 |

## ⚠️ Docker + UFW
Docker كيكتب قواعد iptables ديالو، يعني port منشور كيدوز UFW.
Oracle كيزيد Security List ديالو، ولكن ما نعتمدوش عليه بوحدو.
