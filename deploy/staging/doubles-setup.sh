#!/usr/bin/env bash
# Staging test doubles container (run as root inside Debian 12): Mailpit captures all email (SMTP on 1025,
# API on 8025), sms-capture.py fakes the Android SMS gateway (port 8030) and channel-doubles.py fakes the Telegram
# Bot API and a browser push service (port 8031). Never used in production.
# Usage: doubles-setup.sh <sms-capture-token> <telegram-bot-token>
set -euo pipefail
sms_token="${1:?usage: doubles-setup.sh <sms-capture-token> <telegram-bot-token>}"
telegram_token="${2:?usage: doubles-setup.sh <sms-capture-token> <telegram-bot-token>}"
mailpit_version=v1.35.0
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl python3 >/dev/null
case "$(uname -m)" in
  aarch64 | arm64) arch=arm64 ;;
  x86_64) arch=amd64 ;;
  *) echo "doubles-setup.sh: unsupported architecture $(uname -m)" >&2; exit 1 ;;
esac
if ! grep -q "${mailpit_version#v}" <<<"$(/usr/local/bin/mailpit version 2>/dev/null || true)"; then
  tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/mailpit.tar.gz" \
    "https://github.com/axllent/mailpit/releases/download/$mailpit_version/mailpit-linux-$arch.tar.gz"
  tar -xzf "$tmp/mailpit.tar.gz" -C "$tmp" mailpit
  install -m 0755 "$tmp/mailpit" /usr/local/bin/mailpit
  rm -rf "$tmp"
fi
cat >/etc/systemd/system/mailpit.service <<'UNIT'
[Unit]
Description=Mailpit (staging email capture)
After=network-online.target

[Service]
ExecStart=/usr/local/bin/mailpit --smtp 0.0.0.0:1025 --listen 0.0.0.0:8025 --smtp-auth-accept-any --smtp-auth-allow-insecure
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable -q --now mailpit
systemctl restart mailpit
install -m 0755 /root/sms-capture.py /usr/local/bin/sms-capture
cat >/etc/systemd/system/sms-capture.service <<UNIT
[Unit]
Description=Staging SMS gateway double
After=network-online.target

[Service]
Environment=SMS_CAPTURE_TOKEN=$sms_token
ExecStart=/usr/bin/python3 /usr/local/bin/sms-capture
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable -q --now sms-capture
systemctl restart sms-capture
install -m 0755 /root/channel-doubles.py /usr/local/bin/channel-doubles
cat >/etc/systemd/system/channel-doubles.service <<UNIT
[Unit]
Description=Staging Telegram and web push doubles
After=network-online.target

[Service]
Environment=TELEGRAM_DOUBLE_TOKEN=$telegram_token
ExecStart=/usr/bin/python3 /usr/local/bin/channel-doubles
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable -q --now channel-doubles
systemctl restart channel-doubles
