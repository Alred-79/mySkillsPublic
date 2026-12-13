#!/bin/sh
# Install or update the coding harness. Safe to run again. Options: --config-dir DIR, --skip-plugins
exec python3 "$(dirname "$0")/harness/install.py" "$@"
