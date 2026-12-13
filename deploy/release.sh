#!/usr/bin/env bash
# Build a release tarball of the current working tree (tracked and new, non-ignored files) plus the built web app.
# Usage: deploy/release.sh [output-dir]    Prints the tarball path. Production and staging both install from it.
set -euo pipefail
root="$(git rev-parse --show-toplevel)"
out="${1:-$root/var/release}"
cd "$root"
npm ci --silent
npm run --silent build >/dev/null
mkdir -p "$out"
version="$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)"
tarball="$out/haverhill-$version-$(git rev-parse --short HEAD).tar.gz"
list="$(mktemp)"
git ls-files -co --exclude-standard | grep -v -E '^(tests/|android/|\.claude/|\.github/)' >"$list"
find frontend/dist -type f >>"$list"
COPYFILE_DISABLE=1 tar --no-xattrs -czf "$tarball" -T "$list"
rm -f "$list"
echo "$tarball"
