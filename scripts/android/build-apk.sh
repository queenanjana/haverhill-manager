#!/usr/bin/env bash
# Build the Android app (REQ-031): a WebView on the household server with UnifiedPush reminders.
#   scripts/android/build-apk.sh [debug|release]
# Needs the Android SDK (ANDROID_HOME or ~/Library/Android/sdk) and a JDK 21 or newer (JAVA_HOME; Android Studio's
# bundled one is used when JAVA_HOME is unset). HAVERHILL_SERVER_URL is the server's HTTPS address. A release build
# is signed with the keystore in HAVERHILL_KEYSTORE (passwords in HAVERHILL_KEYSTORE_PASSWORD and
# HAVERHILL_KEY_PASSWORD, alias in HAVERHILL_KEY_ALIAS). HAVERHILL_EXTRA_CA, when set, is a PEM certificate the
# debug build trusts (staging's internal CA); release builds trust the CAs installed on the phone instead.
set -euo pipefail

kind=${1:-release}
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"

: "${HAVERHILL_SERVER_URL:?set HAVERHILL_SERVER_URL to the server address, e.g. https://192.168.1.20}"
case "$HAVERHILL_SERVER_URL" in https://*) ;; *) echo "HAVERHILL_SERVER_URL must start with https://" >&2; exit 2 ;; esac
if [[ -z "${JAVA_HOME:-}" && -d "/Applications/Android Studio.app/Contents/jbr/Contents/Home" ]]; then
  export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
fi
export ANDROID_HOME=${ANDROID_HOME:-$HOME/Library/Android/sdk}
echo "sdk.dir=$ANDROID_HOME" >android/local.properties

# The debug build may also trust one extra CA (generated under the ignored build folder).
debug_res=android/app/build/generated/haverhill-debug-res
rm -f "$debug_res/raw/extra_ca.pem" "$debug_res/xml/network_security_config.xml"
if [[ "$kind" == debug && -n "${HAVERHILL_EXTRA_CA:-}" ]]; then
  mkdir -p "$debug_res/raw" "$debug_res/xml"
  cp "$HAVERHILL_EXTRA_CA" "$debug_res/raw/extra_ca.pem"
  cat >"$debug_res/xml/network_security_config.xml" <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false">
        <trust-anchors>
            <certificates src="system" />
            <certificates src="user" />
            <certificates src="@raw/extra_ca" />
        </trust-anchors>
    </base-config>
</network-security-config>
XML
fi

npx cap sync android
cd android
if [[ "$kind" == release ]]; then
  : "${HAVERHILL_KEYSTORE:?set HAVERHILL_KEYSTORE to the signing keystore}"
  ./gradlew -q assembleRelease
  out=app/build/outputs/apk/release/app-release.apk
else
  ./gradlew -q assembleDebug
  out=app/build/outputs/apk/debug/app-debug.apk
fi
echo "Built android/$out"
