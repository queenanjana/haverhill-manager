#!/usr/bin/env bash
# Install or upgrade the self-hosted ntfy server (REQ-033) when NTFY_BASE_URL is set; called by setup.sh as root.
# ntfy listens on 127.0.0.1:2586; Caddy serves it on its own HTTPS port (ntfy does not support sub-paths).
# Anyone may read a topic whose random name they know (each user's topic is private by being unguessable);
# only the app's own ntfy user may publish. Creates that user and its token on first run and appends
# NTFY_ADMIN_TOKEN to the env file.
set -euo pipefail
env_file="${1:?usage: ntfy-setup.sh <env file>}"
ntfy_version=v2.38.4
# shellcheck disable=SC1090
. "$env_file"
[ -n "${NTFY_BASE_URL:-}" ] || { echo "ntfy-setup.sh: NTFY_BASE_URL is empty; ntfy stays off"; exit 0; }

case "$(uname -m)" in
  aarch64 | arm64) arch=arm64 ;;
  x86_64) arch=amd64 ;;
  *) echo "ntfy-setup.sh: unsupported architecture $(uname -m)" >&2; exit 1 ;;
esac
if [ "$(cat /usr/local/lib/ntfy.version 2>/dev/null || true)" != "$ntfy_version" ]; then
  tmp="$(mktemp -d)"
  name="ntfy_${ntfy_version#v}_linux_$arch"
  curl -fsSL -o "$tmp/ntfy.tar.gz" "https://github.com/binwiederhier/ntfy/releases/download/$ntfy_version/$name.tar.gz"
  tar -xzf "$tmp/ntfy.tar.gz" -C "$tmp" "$name/ntfy"
  install -m 0755 "$tmp/$name/ntfy" /usr/local/bin/ntfy
  install -d /usr/local/lib && printf '%s\n' "$ntfy_version" >/usr/local/lib/ntfy.version
  rm -rf "$tmp"
fi
id ntfy >/dev/null 2>&1 || useradd --system --home-dir /var/lib/ntfy --shell /usr/sbin/nologin ntfy
install -d -o ntfy -g ntfy -m 0750 /var/lib/ntfy
install -d -m 0755 /etc/ntfy
cat >/etc/ntfy/server.yml <<YML
base-url: "$NTFY_BASE_URL"
listen-http: "127.0.0.1:2586"
behind-proxy: true
cache-file: "/var/lib/ntfy/cache.db"
cache-duration: "12h"
auth-file: "/var/lib/ntfy/user.db"
auth-default-access: "read-only"
enable-signup: false
enable-login: false
YML
cat >/etc/systemd/system/ntfy.service <<'UNIT'
[Unit]
Description=ntfy server (reminder notifications)
After=network-online.target

[Service]
User=ntfy
Group=ntfy
ExecStart=/usr/local/bin/ntfy serve --config /etc/ntfy/server.yml
Restart=always
NoNewPrivileges=true
ProtectSystem=full

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable -q ntfy
systemctl restart ntfy

if [ -z "${NTFY_ADMIN_TOKEN:-}" ]; then
  ntfy_cli() { runuser -u ntfy -- /usr/local/bin/ntfy "$@" --config /etc/ntfy/server.yml; }
  for _ in $(seq 1 20); do [ -f /var/lib/ntfy/user.db ] && break; sleep 0.5; done
  if ! grep -q "user haverhill-app" <<<"$(ntfy_cli user list 2>&1 || true)"; then
    NTFY_PASSWORD="$(head -c 32 /dev/urandom | base64 | tr -d '/+=')" ntfy_cli user add --role=admin haverhill-app >/dev/null
  fi
  token="$(ntfy_cli token add --label haverhill-app haverhill-app 2>&1 | grep -oE 'tk_[A-Za-z0-9]+' | head -n 1)"
  [ -n "$token" ] || { echo "ntfy-setup.sh: could not create the app's ntfy token" >&2; exit 1; }
  printf '\n# Added by ntfy-setup.sh: the app publishes to ntfy with this token\nNTFY_ADMIN_TOKEN=%s\n' "$token" >>"$env_file"
fi
echo "ntfy-setup.sh: ntfy $ntfy_version serving $NTFY_BASE_URL"
