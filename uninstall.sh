#!/bin/sh
# Remove everything install.sh added and restore what it replaced. Option: --config-dir DIR
exec python3 "$(dirname "$0")/harness/install.py" --uninstall "$@"
