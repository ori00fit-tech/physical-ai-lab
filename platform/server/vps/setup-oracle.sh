#!/usr/bin/env bash
# setup-oracle.sh — أول تجهيز لـ Oracle Cloud VPS (Ubuntu 22.04/24.04, ARM64 أو x86)
# Usage (على الـ VPS):  sudo bash setup-oracle.sh
#
# كيدير:  updates · Docker · fail2ban · unattended-upgrades · SSH hardening
# ما كيدير: ما كيحل حتى port. كل الخدمات مربوطة بـ 127.0.0.1.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "❌ خاص sudo"; exit 1; }
TARGET_USER="${SUDO_USER:-ubuntu}"

echo "▶ 1/5 System update"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get -y -q upgrade

echo "▶ 2/5 Docker"
if ! command -v docker >/dev/null; then
  apt-get install -y -q docker.io docker-compose-v2
fi
systemctl enable --now docker
usermod -aG docker "$TARGET_USER"

echo "▶ 3/5 Security packages"
apt-get install -y -q fail2ban unattended-upgrades git openssl
systemctl enable --now fail2ban
dpkg-reconfigure -f noninteractive unattended-upgrades

echo "▶ 4/5 SSH hardening"
AUTH_KEYS="/home/$TARGET_USER/.ssh/authorized_keys"
if [ -s "$AUTH_KEYS" ]; then
  cat > /etc/ssh/sshd_config.d/99-lab.conf <<EOF
PasswordAuthentication no
PermitRootLogin no
KbdInteractiveAuthentication no
EOF
  sshd -t && systemctl reload ssh
  echo "  ✅ password login مسدود (SSH key فقط)"
else
  echo "  ⚠️ ما لقيتش SSH key فـ $AUTH_KEYS — ما بدلتش SSH باش ما تتسدش برا."
fi

echo "▶ 5/5 Firewall"
# Oracle Ubuntu images جايين بـ iptables rules (REJECT كلشي غير 22).
# ما كنستعملوش UFW هنا باش ما يتخلطوش. كل الخدمات على 127.0.0.1 أصلاً.
iptables -S INPUT | head -20

cat <<EOF

✅ سالا. التالي:
  1. خرج ودخل من جديد (باش docker group يخدم)
  2. git clone https://github.com/ori00fit-tech/physical-ai-lab
  3. cd physical-ai-lab/platform/server && ./init.sh && docker compose up -d --build
EOF
