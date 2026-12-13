# Deploying haverhill-manager

The app runs in one Debian 12 LXC container on the home server, with a fixed LAN address (for example
`192.168.1.20`). Inside it, `deploy/lxc/setup.sh` installs three systemd services:

| Service | What it does |
|---|---|
| `caddy` | HTTPS on the LAN address with its internal certificate authority; proxies to gunicorn |
| `haverhill-web` | gunicorn running Django on 127.0.0.1:8000; applies migrations every time it starts |
| `haverhill-worker` | Huey worker (heartbeat now; reminders, occurrence generation and backups in later phases) |

ntfy joins them in phase 05. Data lives in `/var/lib/haverhill` (SQLite database, Huey queue, backups).

## First install

1. Create the container on the home server (Incus/LXD or Proxmox), Debian 12, with a fixed LAN address and
   outbound internet (for packages, email and, later, Telegram and push).
2. On your computer, build a release: `deploy/release.sh` (prints the tarball path under `var/release/`).
3. Copy the tarball and `deploy/lxc/setup.sh` into the container, for example with `incus file push`.
4. In the container, as root, create `/etc/haverhill/haverhill.env` from `.env.example` and fill it in. At least:
   `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS` (the LAN address), `ALLOWED_NETWORKS` (home LAN and tailnet, e.g.
   `192.168.1.0/24,100.64.0.0/10`), `PUBLIC_BASE_URL` (`https://192.168.1.20`) and the `EMAIL_*` settings.
   Never set `HAVERHILL_TEST_HOOKS` in production.
5. Run `bash setup.sh haverhill-<version>.tar.gz`. It is safe to run again for upgrades.
6. Create the first administrator: `haverhill-manage create-admin --email you@example.com`. Open the printed
   link (valid 72 hours, single use) on a device that trusts the certificate (below), set a password and enter the
   emailed code.

`haverhill-manage <command>` runs any Django management command as the app user with the app's settings.

## Trusting the certificate on family devices

There is no domain yet, so Caddy's own certificate authority signs the certificate for the LAN address. Each
device installs its root certificate once; until then browsers show a warning.

1. Download the root certificate: `https://192.168.1.20/ca.crt` (accept the one-time warning), or copy
   `/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt` from the container.
2. Install it:
   - **Android, including GrapheneOS:** Settings → Security & privacy → More security & privacy → Encryption &
     credentials → Install a certificate → CA certificate → choose `ca.crt`. (On some versions: Settings →
     Security → Encryption & credentials.) Vanadium and the app then trust the address. The ntfy app (phase 05)
     uses the system store too.
   - **iPhone/iPad:** open the file, install the profile in Settings → General → VPN & Device Management, then
     turn on full trust in Settings → General → About → Certificate Trust Settings.
   - **macOS:** open `ca.crt` in Keychain Access (System keychain) and set it to *Always Trust*.
   - **Windows:** double-click `ca.crt` → Install Certificate → Local Machine → *Trusted Root Certification
     Authorities*.
   - **Firefox** keeps its own store: Settings → Privacy & Security → Certificates → View Certificates →
     Authorities → Import.
3. If a domain is bought later, change the Caddy site address to the domain with a DNS-challenge certificate and
   update `PUBLIC_BASE_URL`; devices then no longer need the root certificate.

## Reaching the app away from home (tailnet)

The app has no tailnet-specific code. On the home server, advertise the home subnet so tailnet devices can reach
the LAN address:

```bash
sudo tailscale up --advertise-routes=192.168.1.0/24
```

Approve the route in the Tailscale admin console (Machines → the server → Edit route settings), and turn on
"Use subnet routes" on Linux clients (`tailscale up --accept-routes`); phones and Macs accept routes by default.
Tailnet clients then open `https://192.168.1.20` as at home. Keep the tailnet range (`100.64.0.0/10`) in
`ALLOWED_NETWORKS` if traffic arrives from tailnet addresses (when the server itself is the subnet router, the
container usually sees the router's LAN address instead).

## Staging on the Mac

`scripts/test/staging-up.sh` builds a release and installs it with the same `setup.sh` into fresh containers on
Colima's Incus runtime (`brew install colima incus`); `scripts/test/staging-down.sh` deletes them. See
`docs/plans/SPEC-001-plan.md` (Staging and local test execution).

## Phones

### Install the web app (any phone or computer)
Open the server's address in the browser and choose **Install** (Chrome, Edge) or **Add to Home Screen** (Safari).
The installed app keeps the last screens it showed, so they stay readable offline; changes need a connection.

### Android app (sideloaded APK, works without Google services)
The APK is a window on the household server. Reminders reach it through UnifiedPush, with the ntfy app as the
distributor, so it works on GrapheneOS and other phones without Google Play services.

Build it on the Mac (needs Android Studio or the Android SDK and a JDK 21 or newer):

```bash
HAVERHILL_SERVER_URL=https://192.168.1.20 HAVERHILL_KEYSTORE=$HOME/haverhill-release.jks HAVERHILL_KEYSTORE_PASSWORD=… scripts/android/build-apk.sh release
```

Create the keystore once with `keytool -genkeypair -keystore ~/haverhill-release.jks -alias haverhill -keyalg RSA
-keysize 3072 -validity 10000` and keep it (and its password) safe: updates must be signed with the same key. The
APK is written to `android/app/build/outputs/apk/release/app-release.apk`.

On each phone:
1. Install the household CA certificate (see **Trusting the certificate on family devices** above).
2. Install the **ntfy** app from F-Droid. In its settings, set the default server to the household ntfy address
   (`https://<server>:<ntfy port>`).
3. Copy the APK to the phone and install it (allow installs from that app when asked).
4. Open Haverhill, allow notifications and sign in. The app registers with ntfy and tells the server; reminders then
   show as Android notifications whenever the phone is at home or on the tailnet.
5. Away from home without the tailnet, the app shows a **Not connected** screen with a **Try again** button.
