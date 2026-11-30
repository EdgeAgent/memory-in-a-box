#!/bin/sh
# Memory in a Box sandbox — one command, no install, no keys.
exec python3 "$(dirname "$0")/run.py" "$@"
