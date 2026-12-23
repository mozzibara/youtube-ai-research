#!/usr/bin/env bash
set -euo pipefail
umask 077
here="$(cd -- "$(dirname -- "$0")" && pwd -P)"
exec /usr/bin/python3 -I -B "$here/ytr-vps-admin.py" "$@"
