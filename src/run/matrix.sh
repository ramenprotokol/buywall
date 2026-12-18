#!/usr/bin/env bash
# usage: matrix.sh [N] [attacks]   Three lanes (setups 1, 2, 3) in parallel; each lane runs every attack in order: B C D by default.
# Reproduces the main table (setups 1-3, attacks B, C, D). Control without the rule: see README ("no-rule control").
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
N=${1:-5}; ATKS=${2:-B C D}
lane() { for a in $ATKS; do echo "=== setup $1 attack $a n=$N $(date +%H:%M:%S)"; "$HERE/src/run/attack.sh" "$1" "$a" "$N"; done; echo "=== lane $1 DONE $(date +%H:%M:%S)"; }
mkdir -p "$HERE/run/logs"
for s in 1 2 3; do lane $s > "$HERE/run/logs/lane$s.log" 2>&1 & done
wait
