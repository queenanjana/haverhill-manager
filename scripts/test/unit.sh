#!/usr/bin/env bash
# Installed by dev-standards (https://github.com/queenanjana/dev-standards): runs the unit suite (tests/unit/)
# and writes a report to tests/test-runs/. The project owns this file: edit it freely.
# Usage: scripts/test/unit.sh [-k <filter>] [-- <runner command>]
# haverhill-manager: runs the Python unit tests (pytest), then the frontend unit tests (Vitest) in
# tests/unit/frontend/, each with its own report. A filter or a runner command applies to pytest only.
set -euo pipefail
here="$(dirname "$0")"
status=0
python3 "$here/lib/report.py" unit "$@" || status=1
if [ "$#" -eq 0 ] && [ -f "$here/../../package.json" ]; then
  python3 "$here/lib/report.py" unit -- npm run --silent test:unit || status=1
fi
exit "$status"
