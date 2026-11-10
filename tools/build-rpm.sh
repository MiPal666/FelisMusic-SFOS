#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -f vendor/runtime.zip ]; then
    python3 -B tools/prepare_vendor.py
fi
felismusic_sfdk="${FELISMUSIC_SFDK:-$HOME/SailfishOS/bin/sfdk}"
exec "$felismusic_sfdk" -c "target=${FELISMUSIC_SDK_TARGET:-SailfishOS-5.1.0.11-aarch64.default}" build
