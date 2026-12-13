#!/usr/bin/env bash
# Installed by dev-standards (https://github.com/queenanjana/dev-standards): runs the unit suite (tests/unit/)
# and writes a report to tests/test-runs/. The project owns this file: edit it freely.
# Usage: scripts/test/unit.sh [-k <filter>] [-- <runner command>]
# haverhill-manager: runs the Python unit tests (pytest), then the frontend unit tests (Vitest) in
# tests/unit/frontend/, then the Android app's unit tests in tests/unit/android/ (Gradle, when a JDK and the
# Android SDK are found),
# each with its own report. A filter or a runner command applies to pytest only.
set -euo pipefail
here="$(dirname "$0")"
status=0
python3 "$here/lib/report.py" unit "$@" || status=1
if [ "$#" -eq 0 ] && [ -f "$here/../../package.json" ]; then
  python3 "$here/lib/report.py" unit -- npm run --silent test:unit || status=1
  studio_jdk="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
  if [ -z "${JAVA_HOME:-}" ] && [ -d "$studio_jdk" ]; then export JAVA_HOME="$studio_jdk"; fi
  if [ -z "${ANDROID_HOME:-}" ] && [ -d "$HOME/Library/Android/sdk" ]; then export ANDROID_HOME="$HOME/Library/Android/sdk"; fi
  if [ -x "$here/../../android/gradlew" ] && [ -n "${ANDROID_HOME:-}" ] \
    && { [ -n "${JAVA_HOME:-}" ] || command -v javac >/dev/null; }; then
    python3 "$here/lib/report.py" unit -- "$here/../../android/gradlew" -q -p "$here/../../android" testDebugUnitTest || status=1
  fi
fi
exit "$status"
