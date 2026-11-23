#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."

if (( $# > 1 )) || [[ -n "${1-}" && "$1" != --release ]]; then
    echo "Usage: $0 [--release]" >&2
    exit 2
fi

# Hold the lock through the build so another invocation cannot change its spec.
exec 9<rpm
flock 9

if ! python3 -B tools/prepare_vendor.py --check; then
    python3 -B tools/prepare_vendor.py --update
fi

spec=rpm/harbour-felismusic.spec
release=$(sed -nE 's/^Release:[[:blank:]]*([0-9]+)[[:blank:]]*$/\1/p' "$spec")
if [[ ! "$release" =~ ^[0-9]+$ ]]; then
    echo "Expected a numeric Release in $spec" >&2
    exit 1
fi
if [[ "${1-}" != --release ]]; then
    release=$((10#$release + 1))
    sed -i -E "s/^(Release:[[:blank:]]*)[0-9]+[[:blank:]]*$/\1$release/" "$spec"
fi
echo "RPM Release: $release"

felismusic_sfdk="${FELISMUSIC_SFDK:-$HOME/SailfishOS/bin/sfdk}"
"$felismusic_sfdk" -c "target=${FELISMUSIC_SDK_TARGET:-SailfishOS-5.1.0.11-aarch64.default}" -c no-fix-version build 9<&-
