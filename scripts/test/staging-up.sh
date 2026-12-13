#!/usr/bin/env bash
# Bring up a fresh staging environment on this Mac and deploy the current worktree (see docs/plans/SPEC-001-plan.md).
# Usage: scripts/test/staging-up.sh [--target <name>]
#
# Colima (profile STAGING_COLIMA_PROFILE, default "haverhill") runs Incus; two Debian 12 LXC containers are
# launched from scratch for this worktree: <prefix>-app (installed with deploy/lxc/setup.sh, like production) and
# <prefix>-doubles (Mailpit and other test doubles). The prefix is hvh-stg-pNN for a phase branch, hvh-stg-main
# otherwise. Incus NAT proxy devices publish them on the Colima VM address, keeping client addresses intact.
# Writes tests/test-runs/staging.env (read by the acceptance and integration conftests) and tests/test-runs/.staging.
set -euo pipefail

target=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --target) target="${2:-}"; shift 2 ;;
    *) echo "staging-up.sh: unknown argument $1" >&2; exit 2 ;;
  esac
done
root="$(git rev-parse --show-toplevel)"
cd "$root"
profile="${STAGING_COLIMA_PROFILE:-haverhill}"
remote="colima-$profile"
image="${STAGING_IMAGE:-images:debian/12}"
branch="$(git rev-parse --abbrev-ref HEAD)"
phase="$(printf '%s' "$branch" | sed -nE 's#^spec-[0-9]+/phase-([0-9]+).*#\1#p')"
slot=$((10#${phase:-0}))
prefix="hvh-stg-$([ -n "$phase" ] && printf 'p%02d' "$slot" || printf main)"
[ -n "$target" ] && prefix="$prefix-$target"
app="$prefix-app"
doubles="$prefix-doubles"
app_ip="192.168.100.$((20 + slot * 2))"
doubles_ip="192.168.100.$((21 + slot * 2))"
https_port=$((8400 + slot))
mail_port=$((8500 + slot))
ntfy_port=$((8600 + slot))
runs="$root/tests/test-runs"
mkdir -p "$runs"

command -v colima >/dev/null || { echo "staging-up.sh: install Colima (brew install colima incus)" >&2; exit 1; }
if ! colima status "$profile" >/dev/null 2>&1; then
  colima start "$profile" --runtime incus --cpu 4 --memory 6 --disk 40 --vm-type vz
fi
vm_ip="$(colima list --json | python3 -c "import json,sys
for line in sys.stdin:
    d = json.loads(line)
    if d.get('name') == '$profile':
        print(d.get('address', ''))")"
[ -n "$vm_ip" ] || { echo "staging-up.sh: Colima VM $profile has no address" >&2; exit 1; }

echo "staging-up: building release"
tarball="$(deploy/release.sh "$root/var/release")"

launch() {  # name ip
  incus delete -f "$remote:$1" >/dev/null 2>&1 || true
  incus init -q "$image" "$remote:$1"
  incus config device override "$remote:$1" eth0 ipv4.address="$2" >/dev/null
  incus start "$remote:$1"
  for _ in $(seq 1 60); do
    incus exec "$remote:$1" -- sh -c 'getent hosts deb.debian.org >/dev/null' 2>/dev/null && return 0
    sleep 1
  done
  echo "staging-up.sh: $1 has no network" >&2
  return 1
}

echo "staging-up: launching $doubles and $app"
launch "$doubles" "$doubles_ip"
launch "$app" "$app_ip"
incus config device add -q "$remote:$app" https proxy listen="tcp:$vm_ip:$https_port" connect="tcp:$app_ip:443" nat=true
incus config device add -q "$remote:$app" ntfy proxy listen="tcp:$vm_ip:$ntfy_port" connect="tcp:$app_ip:$ntfy_port" nat=true
incus config device add -q "$remote:$doubles" mailapi proxy listen="tcp:$vm_ip:$mail_port" connect="tcp:$doubles_ip:8025" nat=true

incus file push -q deploy/staging/doubles-setup.sh "$remote:$doubles/root/doubles-setup.sh"
sms_token="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
incus file push -q deploy/staging/sms-capture.py "$remote:$doubles/root/sms-capture.py"
telegram_token="$(python3 -c 'import secrets; print("1234:" + secrets.token_urlsafe(24))')"
incus file push -q deploy/staging/channel-doubles.py "$remote:$doubles/root/channel-doubles.py"
incus exec "$remote:$doubles" -- bash /root/doubles-setup.sh "$sms_token" "$telegram_token"
vapid="$(uv run --quiet python -c 'import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
key = ec.generate_private_key(ec.SECP256R1())
b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip("=")
private = key.private_numbers().private_value.to_bytes(32, "big")
public = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
print(b64(public), b64(private))')"

secret="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')"
envfile="$(mktemp)"
cat >"$envfile" <<ENV
DJANGO_SECRET_KEY=$secret
ALLOWED_HOSTS=$vm_ip,$app_ip,localhost
ALLOWED_NETWORKS=${STAGING_ALLOWED_NETWORKS:-${vm_ip%.*}.0/24,127.0.0.1/32}
PUBLIC_BASE_URL=https://$vm_ip:$https_port
CADDY_SITE_ADDRESSES=$vm_ip
CADDY_DEFAULT_SNI=$vm_ip
EMAIL_HOST=$doubles_ip
EMAIL_PORT=1025
EMAIL_USE_TLS=0
EMAIL_FROM=haverhill@staging.test
SMS_PROVIDER=android_gateway
SMS_GATEWAY_URL=http://$doubles_ip:8030
SMS_GATEWAY_TOKEN=$sms_token
TELEGRAM_BOT_TOKEN=$telegram_token
TELEGRAM_BOT_USERNAME=HaverhillStagingBot
TELEGRAM_API_BASE=http://$doubles_ip:8031
NTFY_BASE_URL=https://$vm_ip:$ntfy_port
VAPID_PUBLIC_KEY=${vapid% *}
VAPID_PRIVATE_KEY=${vapid#* }
VAPID_SUBJECT=mailto:haverhill@staging.test
HAVERHILL_TEST_HOOKS=1
NOTIFICATION_BACKOFF_SECONDS=2,4,8
ENV
incus exec "$remote:$app" -- install -d -m 0755 /etc/haverhill
incus file push -q --mode 0640 "$envfile" "$remote:$app/etc/haverhill/haverhill.env"
rm -f "$envfile"
incus file push -q "$tarball" "$remote:$app/root/release.tar.gz"
incus file push -q deploy/lxc/setup.sh "$remote:$app/root/setup.sh"
echo "staging-up: installing the app (deploy/lxc/setup.sh)"
incus exec "$remote:$app" -- bash /root/setup.sh /root/release.tar.gz

ca="$runs/staging-ca-$prefix.crt"
base="https://$vm_ip:$https_port"
for _ in $(seq 1 90); do
  if incus file pull -q "$remote:$app/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt" "$ca" 2>/dev/null &&
    curl -fsS --cacert "$ca" "$base/v1/health" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done
curl -fsS --cacert "$ca" "$base/v1/health" >/dev/null || { echo "staging-up.sh: $base/v1/health is not healthy" >&2; exit 1; }

cat >"$runs/staging.env" <<ENV
ACCEPTANCE_BASE_URL=$base
ACCEPTANCE_CA_BUNDLE=$ca
MAILPIT_URL=http://$vm_ip:$mail_port
STAGING_APP_EXEC=incus exec $remote:$app --cwd /tmp --
STAGING_DOUBLES_EXEC=incus exec $remote:$doubles --cwd /tmp --
STAGING_APP_INTERNAL_URL=https://$app_ip
NTFY_URL=https://$vm_ip:$ntfy_port
PUSH_DOUBLE_URL=http://$doubles_ip:8031/push
STAGING_REMOTE=$remote
STAGING_APP=$app
ENV
printf 'services: %s (caddy, haverhill-web, haverhill-worker, haverhill-telegram, ntfy), %s (mailpit, sms-capture, channel-doubles)\ndeploy: %s at %s\n' \
  "$app" "$doubles" "$(basename "$tarball")" "$base" >"$runs/.staging"
echo "staging-up: ready at $base (CA: ${ca#"$root"/})"
