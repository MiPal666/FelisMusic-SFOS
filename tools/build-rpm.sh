#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! python3 -B tools/prepare_vendor.py --check; then
    python3 -B tools/prepare_vendor.py --update
fi
felismusic_sfdk="${FELISMUSIC_SFDK:-$HOME/SailfishOS/bin/sfdk}"
exec "$felismusic_sfdk" -c "target=${FELISMUSIC_SDK_TARGET:-SailfishOS-5.1.0.11-aarch64.default}" build
