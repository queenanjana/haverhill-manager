#!/usr/bin/env bash
# Delete this worktree's staging containers (see staging-up.sh). Usage: scripts/test/staging-down.sh [--target <name>]
set -euo pipefail
target=""
[ "${1:-}" = "--target" ] && target="${2:-}"
root="$(git rev-parse --show-toplevel)"
remote="colima-${STAGING_COLIMA_PROFILE:-haverhill}"
branch="$(git -C "$root" rev-parse --abbrev-ref HEAD)"
phase="$(printf '%s' "$branch" | sed -nE 's#^spec-[0-9]+/phase-([0-9]+).*#\1#p')"
prefix="hvh-stg-$([ -n "$phase" ] && printf 'p%02d' "$((10#$phase))" || printf main)"
[ -n "$target" ] && prefix="$prefix-$target"
for name in "$prefix-app" "$prefix-doubles"; do
  incus delete -f "$remote:$name" 2>/dev/null && echo "staging-down: deleted $name" || true
done
rm -f "$root/tests/test-runs/staging.env" "$root/tests/test-runs/.staging"
