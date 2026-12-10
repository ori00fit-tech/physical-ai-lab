#!/usr/bin/env bash
# wireguard.sh — Phase 2: VPN خاص بين VPS والأجهزة (ESP32 / PS4 / Mac / هاتف).
#
#   sudo bash wireguard.sh setup              مرة وحدة على الـ VPS
#   sudo bash wireguard.sh add-peer <name>            PC / هاتف / PS4
#   sudo bash wireguard.sh add-peer <name> --esp32    ESP32 (بلا PresharedKey: library ما كتدعموش)
#   sudo bash wireguard.sh list
#
# الشبكة: 10.13.13.0/24 · VPS = 10.13.13.1 · UDP 51820
# MQTT كيسمع غير على 10.13.13.1 → ما كيبانش للإنترنت، غير للي عندو key.
#
# ⚠️ Oracle Cloud: زيد Ingress rule فـ Security List (VCN → Security Lists):
#    Source 0.0.0.0/0 · UDP · Destination port 51820
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "❌ خاص sudo"; exit 1; }
WG_DIR=/etc/wireguard
CONF=$WG_DIR/wg0.conf
NET=10.13.13
PORT=51820
PEERS=$WG_DIR/peers

public_ip() {
  curl -fsS --max-time 5 https://ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}'
}

cmd_setup() {
  apt-get install -y -q wireguard-tools iptables-persistent
  umask 077
  mkdir -p "$PEERS"
  if [ -f "$CONF" ]; then
    echo "ℹ️ $CONF موجود — ما بدلتوش."
  else
    wg genkey | tee $WG_DIR/server.key | wg pubkey > $WG_DIR/server.pub
    cat > "$CONF" <<EOF
[Interface]
Address = $NET.1/24
ListenPort = $PORT
PrivateKey = $(cat $WG_DIR/server.key)
# الأجهزة ما كيشوفوش بعضياتهم (غير الـ VPS)
PostUp = iptables -A FORWARD -i wg0 -o wg0 -j DROP
PostDown = iptables -D FORWARD -i wg0 -o wg0 -j DROP
EOF
  fi

  # Oracle Ubuntu images: INPUT فيه REJECT فالآخر → نزيدو القاعدة قبلو
  if ! iptables -C INPUT -p udp --dport $PORT -j ACCEPT 2>/dev/null; then
    iptables -I INPUT 1 -p udp --dport $PORT -j ACCEPT
  fi
  netfilter-persistent save >/dev/null

  systemctl enable --now wg-quick@wg0

  # Docker خاصو يبدا من بعد wg0، وإلا ما يقدرش يربط 10.13.13.1:1883
  mkdir -p /etc/systemd/system/docker.service.d
  cat > /etc/systemd/system/docker.service.d/after-wg.conf <<EOF
[Unit]
After=wg-quick@wg0.service
Wants=wg-quick@wg0.service
EOF
  systemctl daemon-reload

  cat <<EOF

✅ WireGuard خدام على $NET.1 (UDP $PORT)
التالي:
  1. Oracle Security List: UDP $PORT مفتوح (شوف فوق)
  2. platform/server/.env:  MQTT_BIND=$NET.1   (و API_BIND=$NET.1 إلا بغيتي dashboard عبر VPN)
  3. docker compose up -d
  4. sudo bash wireguard.sh add-peer esp32-node-1
EOF
}

cmd_add_peer() {
  local name="${1:?usage: wireguard.sh add-peer <name> [--esp32]}"
  local esp32=false
  [ "${2:-}" = "--esp32" ] && esp32=true
  [[ "$name" =~ ^[a-z0-9-]{2,32}$ ]] || { echo "❌ name: [a-z0-9-] (2–32)"; exit 1; }
  [ -f "$CONF" ] || { echo "❌ دير setup الأول"; exit 1; }
  [ -f "$PEERS/$name.conf" ] && { echo "❌ '$name' موجود: $PEERS/$name.conf"; exit 1; }

  # أول IP خاوي من .2 لـ .254
  local used ip=""
  used=$(grep -ho "$NET\.[0-9]*/32" "$CONF" | cut -d. -f4 | cut -d/ -f1 || true)
  for i in $(seq 2 254); do
    if ! grep -qx "$i" <<<"$used"; then ip="$NET.$i"; break; fi
  done
  [ -n "$ip" ] || { echo "❌ الشبكة عامرة"; exit 1; }

  umask 077
  local key pub psk_line=""
  key=$(wg genkey); pub=$(wg pubkey <<<"$key")
  $esp32 || psk_line="PresharedKey = $(wg genpsk)"
  {
    printf '\n[Peer]\n# %s\nPublicKey = %s\n' "$name" "$pub"
    [ -n "$psk_line" ] && echo "$psk_line"
    echo "AllowedIPs = $ip/32"
  } >> "$CONF"
  wg syncconf wg0 <(wg-quick strip wg0)

  local endpoint
  endpoint="$(public_ip):$PORT"
  {
    printf '[Interface]\nAddress = %s/32\nPrivateKey = %s\n\n[Peer]\nPublicKey = %s\n' "$ip" "$key" "$(cat $WG_DIR/server.pub)"
    [ -n "$psk_line" ] && echo "$psk_line"
    printf 'Endpoint = %s\nAllowedIPs = %s.1/32\nPersistentKeepalive = 25\n' "$endpoint" "$NET"
  } > "$PEERS/$name.conf"

  echo "✅ '$name' = $ip"
  if ! $esp32; then
    cat <<EOF

── PC / هاتف (WireGuard app): $PEERS/$name.conf
   هاتف: apt install qrencode && qrencode -t ansiutf8 < $PEERS/$name.conf
EOF
    return
  fi
  cat <<EOF

── ESP32: زيد هادشي فـ shared/include/secrets.h
#define WG_LOCAL_IP       "$ip"
#define WG_PRIVATE_KEY    "$key"
#define WG_PEER_PUBLIC    "$(cat $WG_DIR/server.pub)"
#define WG_ENDPOINT       "${endpoint%:*}"
#define WG_ENDPOINT_PORT  $PORT
#define MQTT_HOST         "$NET.1"
(بدّل MQTT_HOST القديم بهادا. الـ private key ما كيتعاودش يتطبع — نسخو دابا)
EOF
}

cmd_list() { wg show wg0; }

case "${1:-}" in
  setup)    cmd_setup ;;
  add-peer) shift; cmd_add_peer "$@" ;;
  list)     cmd_list ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac
