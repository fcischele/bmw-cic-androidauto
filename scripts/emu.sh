#!/usr/bin/env bash
# Try the built zip without a car: ./scripts/emu.sh [zip] [--sd] [--unplug] (docs/guide/emulator.md)
set -euo pipefail
cd "$(dirname "$0")/.."
export HOST_UID=$(id -u) HOST_GID=$(id -g)
docker compose build -q emu
docker compose run --rm emu "$@"
