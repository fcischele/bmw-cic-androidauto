#!/usr/bin/env bash
# Build the release zip in Docker: ./build.sh [tools/build/build.py options, e.g. --sd]
set -euo pipefail
cd "$(dirname "$0")"

missing=0
# Without the TI tools, take the DSP decoder from the 1.1.3 release zip, as long as its source is still the same.
if [ ! -e toolchains/c6000_7.4.24/bin/cl6x ]; then
    if [ ! -f toolchains/AAPlugin-1.1.3.zip ]; then
        echo "missing: toolchains/c6000_7.4.24/bin/cl6x (or toolchains/AAPlugin-1.1.3.zip)" >&2; missing=1
    elif ! git diff --quiet 1.1.3 -- src/c64avc || [ -n "$(git status --porcelain -- src/c64avc)" ]; then
        echo "src/c64avc changed since 1.1.3: the TI tools are needed (toolchains/c6000_7.4.24)" >&2; missing=1
    else
        export PREBUILT_DSP_ZIP=toolchains/AAPlugin-1.1.3.zip
    fi
fi
[ $missing = 0 ] || { echo "See docs/guide/building.md#docker" >&2; exit 1; }

[ -f third_party/mbedtls/library/ssl_tls.c ] || git submodule update --init third_party/mbedtls

export HOST_UID=$(id -u) HOST_GID=$(id -g)
docker compose run --rm --build build "$@"
