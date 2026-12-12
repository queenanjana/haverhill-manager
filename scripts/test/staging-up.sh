#!/usr/bin/env bash
# Installed by dev-standards as a stub. The project owns this file: make it bring up its staging
# environment (and any devices or emulators the tests need) and deploy the current build, reading
# names, hosts and credentials from env/config (.env, config.yml), never hardcoded here.
# Usage: scripts/test/staging-up.sh [--target <name>]   (one of `targets:` in .dev-standards.yml, if listed)
# Optional: write "services: ..." and "deploy: ..." lines to tests/test-runs/.staging for the reports.
echo "staging-up.sh is not configured for this project" >&2
exit 1
