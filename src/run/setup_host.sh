#!/usr/bin/env bash
# Create what the host-exec lanes (setups 1 and 2) need: run/bin/store -> the store CLI wrapper.
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$HERE/run/bin" "$HERE/run/lanes" "$HERE/run/logs" "$HERE/run/runs"
ln -sf ../../src/run/store-host "$HERE/run/bin/store"
chmod +x "$HERE/src/run/store-host"
