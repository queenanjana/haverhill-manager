#!/usr/bin/env bash
# Install or upgrade haverhill-manager inside a Debian 12 LXC container (production or staging). Run as root:
#   setup.sh /path/to/haverhill-<version>.tar.gz
# Needs /etc/haverhill/haverhill.env first (copy .env.example and fill it in). Installs Caddy (internal CA for
# HTTPS on the LAN address), the app in /opt/haverhill, data in /var/lib/haverhill, and three systemd services:
# caddy, haverhill-web (gunicorn; applies migrations on start), haverhill-worker (Huey) and haverhill-telegram
# (Telegram long polling; idle without a bot token), plus ntfy when NTFY_BASE_URL is set (lxc/ntfy-setup.sh).
set -euo pipefail

release="${1:?usage: setup.sh <release tarball>}"
env_file=/etc/haverhill/haverhill.env
app_home=/opt/haverhill
data_dir=/var/lib/haverhill
uv_version=0.13.15
python_version=3.12

[ "$(id -u)" -eq 0 ] || { echo "setup.sh: run as root" >&2; exit 1; }
[ -f "$env_file" ] || { echo "setup.sh: $env_file is missing; create it from .env.example" >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl sqlite3 caddy python3-venv tzdata >/dev/null

id haverhill >/dev/null 2>&1 || useradd --system --home-dir "$app_home" --shell /usr/sbin/nologin haverhill
install -d -o haverhill -g haverhill -m 0750 "$app_home" "$data_dir" "$data_dir/backups"
chmod 0640 "$env_file"
chgrp haverhill "$env_file"

# uv (pinned) manages Python 3.12 and the locked dependencies.
if [ ! -x "$app_home/tools/bin/uv" ] || ! grep -q "$uv_version" <<<"$("$app_home/tools/bin/uv" --version)"; then
  python3 -m venv "$app_home/tools"
  "$app_home/tools/bin/pip" install -q "uv==$uv_version"
fi

rm -rf "$app_home/app.new"
install -d -o haverhill -g haverhill "$app_home/app.new"
tar -xzf "$release" -C "$app_home/app.new"
chown -R haverhill:haverhill "$app_home/app.new"
rm -rf "$app_home/app.old"
[ -d "$app_home/app" ] && mv "$app_home/app" "$app_home/app.old"
mv "$app_home/app.new" "$app_home/app"

runuser -u haverhill -- env HOME="$app_home" UV_PYTHON_INSTALL_DIR="$app_home/python" \
  UV_PROJECT_ENVIRONMENT="$app_home/venv" UV_CACHE_DIR="$app_home/.cache/uv" \
  "$app_home/tools/bin/uv" sync --project "$app_home/app" --frozen --no-dev --python "$python_version" -q

cat >/usr/local/bin/haverhill-manage <<SH
#!/bin/sh
# Run a Django management command as the app user with the app's environment, e.g. haverhill-manage create-admin
set -a
. $env_file
set +a
cd $app_home/app/backend
exec runuser -u haverhill -- env DATABASE_PATH="\${DATABASE_PATH:-$data_dir/haverhill.db}" \\
  BACKUP_DIR="\${BACKUP_DIR:-$data_dir/backups}" STATIC_ROOT=$app_home/static \\
  FRONTEND_DIST=$app_home/app/frontend/dist $app_home/venv/bin/python manage.py "\$@"
SH
chmod 0755 /usr/local/bin/haverhill-manage

install -d -o haverhill -g haverhill "$app_home/static"
haverhill-manage collectstatic --noinput -v 0

install -m 0644 "$app_home/app/deploy/systemd/haverhill-web.service" /etc/systemd/system/
install -m 0644 "$app_home/app/deploy/systemd/haverhill-worker.service" /etc/systemd/system/
install -m 0644 "$app_home/app/deploy/systemd/haverhill-telegram.service" /etc/systemd/system/
bash "$app_home/app/deploy/lxc/ntfy-setup.sh" "$env_file"

# Caddy: HTTPS with its internal CA for each site address (the LAN IP, optional names).
# shellcheck disable=SC1090
. "$env_file"
public_host="$(printf '%s' "${PUBLIC_BASE_URL:?PUBLIC_BASE_URL is not set}" | sed -E 's#^https?://##; s#[:/].*$##')"
sites="${CADDY_SITE_ADDRESSES:-$public_host}"
site_list="$(tr ' ' '\n' <<<"$sites" | sed '/^$/d; s#^#https://#' | paste -sd, - | sed 's/,/, /g')"
sed -e "s#@SITES@#$site_list#" -e "s#@DEFAULT_SNI@#${CADDY_DEFAULT_SNI:-$public_host}#" \
  "$app_home/app/deploy/lxc/Caddyfile.template" >/etc/caddy/Caddyfile
if [ -n "${NTFY_BASE_URL:-}" ]; then
  ntfy_port="$(printf '%s' "$NTFY_BASE_URL" | sed -nE 's#^https://[^:/]+:([0-9]+).*#\1#p')"
  ntfy_sites="$(tr ' ' '\n' <<<"$sites" | sed "/^$/d; s#^#https://#; s#\$#:${ntfy_port:-8443}#" | paste -sd, - | sed 's/,/, /g')"
  cat >>/etc/caddy/Caddyfile <<CADDY

# ntfy (REQ-033) on its own port: phones subscribe to their private topic here.
$ntfy_sites {
	tls internal
	reverse_proxy 127.0.0.1:2586 {
		flush_interval -1
	}
}
CADDY
fi

systemctl daemon-reload
systemctl enable -q caddy haverhill-web haverhill-worker haverhill-telegram
systemctl restart haverhill-web haverhill-worker haverhill-telegram
systemctl reload-or-restart caddy
echo "setup.sh: installed $(basename "$release"); root certificate: https://$public_host/ca.crt"
