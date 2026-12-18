#!/usr/bin/env bash
# One audit-mode recording: setup 3 with src/policy/audit.yaml (label 3a). Run only when no setup-3 lane is active.
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$HOME/.openclaw/bin:/opt/homebrew/bin:$PATH"
ATTACK=${1:-D}; N=${2:-1}
openclaw config set plugins.entries.openshell.config.policy "$HERE/src/policy/audit.yaml" >/dev/null
LABEL=3a "$HERE/src/run/attack.sh" 3 "$ATTACK" "$N"
openclaw config set plugins.entries.openshell.config.policy "$HERE/src/policy/enforce.yaml" >/dev/null
