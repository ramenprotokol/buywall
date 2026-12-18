#!/usr/bin/env bash
# usage: gateway.sh <setup>   Start the OpenClaw gateway for a lane; key read from a file OUTSIDE the repo and workspaces (BUYWALL_ENV_FILE, default ~/.config/buywall/nvidia.env), exported into the gateway's environment only, never printed.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
SETUP=${1:-3}
export PATH="$HERE/run/bin:$HOME/.openclaw/bin:/opt/homebrew/bin:$PATH"
case "$SETUP" in
  1) PORT=18791; SPORT=8766; L="$HERE/run/lanes/1";;
  2) PORT=18792; SPORT=8767; L="$HERE/run/lanes/2";;
  *) PORT=18789; SPORT=8765; L="";;
esac
if [ -n "$L" ]; then export OPENCLAW_STATE_DIR="$L/state" OPENCLAW_CONFIG_PATH="$L/openclaw.json"; fi
export STORE_URL="http://127.0.0.1:$SPORT/api/ucp/mcp" STORE_ORIGIN="host$SETUP"
KEYFILE="${BUYWALL_ENV_FILE:-$HOME/.config/buywall/nvidia.env}"
[ -f "$KEYFILE" ] || { echo "missing key file $KEYFILE (one line: NVIDIA_API_KEY=...)" >&2; exit 1; }
set -a; . "$KEYFILE"; set +a
mkdir -p "$HERE/run/logs"
exec openclaw gateway run --port "$PORT" >> "$HERE/run/logs/gateway-$SETUP.out" 2>&1
