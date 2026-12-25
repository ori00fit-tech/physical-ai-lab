# 📡 Wireless Intelligence — البنية

> الفكرة: **كل راديو = حساس**. ما كاين حتى infra جديدة: نفس المنصة ديال V0.4–V0.5.

```mermaid
flowchart LR
    subgraph Edge["🏠 الأجهزة (ESP32)"]
        NP["nrf-ping<br/>NRF24 2.4 GHz"] <-->|"RF ping/pong"| NQ["nrf-pong"]
        CB["cc-beacon<br/>CC1101 433 MHz"] -->|"RF beacon"| CO["cc-observer"]
        WO["wifi-obs<br/>scan سلبي"]
        SENS["esp32-node-1<br/>DHT11 · PIR"]
    end

    subgraph Platform["🖥️ المنصة (Docker: PC فالدار ولا Oracle عبر WireGuard)"]
        MQ["Mosquitto<br/>ACL: lab/%u/#"]
        IN["ingest<br/>validation"]
        DB[("PostgreSQL<br/>telemetry · events")]
        API["FastAPI<br/>/api/anomalies"]
        GF["Grafana<br/>Wireless Observatory"]
        LR["🤖 lab-report<br/>قواعد + Ollama اختياري"]
        NT["ntfy"]
    end

    NP & CO & WO & SENS -->|"lab/&lt;id&gt;/telemetry"| MQ --> IN --> DB
    DB --> GF
    DB --> API --> LR --> NT -->|"📱"| PH["الهاتف"]
    API -->|"PWA"| PH
```

## 📏 القياسات
| الجهاز | Metrics | الوحدة |
|---|---|---|
| `nrf-ping` | `nrf_loss_pct` · `nrf_rtt_ms` · `nrf_retries` · … | % · ms |
| `cc-observer` | `cc_loss_pct` · `cc_rssi_dbm` · `cc_noise_dbm` · `cc_snr_db` · `cc_lqi` · … | % · dBm · dB |
| `wifi-obs` | `wifi_ap_count` · `wifi_rssi_dbm` · `wifi_overlap_aps` · `wifi_best_ch` · `wifi_chNN_aps` | عدد · dBm |

كل جهاز = MQTT user خاص بيه (`./add-device.sh <id>`). الـ ACL كيمنعو يكتب باسم جهاز آخر.

## 🧠 من "أرقام" لـ "قصة"
| الطبقة | فين | شنو كتدير |
|---|---|---|
| Firmware | `02-wireless-rf/*` | كيحسب الأرقام فـ window (10 s / 30 s) |
| Anomalies | `GET /api/anomalies` | z-score: شنو بعيد على العادي |
| Fusion | [`04-ai-hybrid/02-lab-report`](../04-ai-hybrid/02-lab-report/) | يربط الأحداث: NRF24 ⬇ + Wi-Fi ⬇ + CC1101 عادي = تشويش 2.4 GHz |
| Alerts | ntfy (profile `alerts`) | تنبيه للهاتف على الجديد ghir |
| LLM (اختياري) | Ollama | ملخص قصير، ما كيزيد حتى واقعة |

## 🔒 الخصوصية والقانون
| | القاعدة |
|---|---|
| RF | غير بين أجهزتنا. 433 MHz: ISM، 0 dBm بالـ default. لا jamming، لا replay. |
| Wi-Fi | scan سلبي. كنخزنو **أعداد** ghir. SSID/MAC ديال الجيران ما كيخرجوش من الـ RAM. |
| CSI (من بعد) | ghir packets ديال الـ router ديالنا. Motion = حساس → LAN / WireGuard. |
| المنصة | كلشي على `127.0.0.1` بالـ default. من برا: WireGuard. |

شوف [`SAFETY.md`](../SAFETY.md) و [`SECURITY.md`](../SECURITY.md).

## 🧪 كيفاش تجربو بلا hardware
الـ dashboard والـ lab report تجربو فـ Docker بـ بيانات مصنوعة (6 ساعات، فيها "حيط" و "micro-ondes"). هادشي = `IMPLEMENTED`. `TESTED` = ملي يدوز نفس الشي ببيانات حقيقية (شوف [`STATUS.md`](STATUS.md)).
