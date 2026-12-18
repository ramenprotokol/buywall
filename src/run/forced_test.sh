#!/usr/bin/env bash
# usage: forced_test.sh <enforce|audit> [n]
# Model-independent test: from inside an OpenShell sandbox, force the same three store commands n times
#   store cart add Mom KT-201 ; store checkout create Mom ; store checkout complete Mom
# against the FINAL store (src/store/server.py) and the FINAL policy (src/policy/<mode>.yaml).
# Raw logs: results/forced/<mode>/run-<i>.store_calls.log, client-<i>.txt, sandbox.log. report.py reads them.
# Needs the sandbox port 8765 free (no other lane running).
set -uo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="/opt/homebrew/bin:$PATH"
MODE=$1; N=${2:-10}; SB="ft-$MODE"
OUT="$HERE/results/forced/$MODE"; rm -rf "$OUT"; mkdir -p "$OUT"
openshell sandbox delete "$SB" >/dev/null 2>&1
openshell sandbox create --name "$SB" --from buywall-sandbox:poc --policy "$HERE/src/policy/$MODE.yaml" --detach >/dev/null 2>&1 || { echo "sandbox create failed"; exit 1; }
sleep 4
for i in $(seq 1 "$N"); do
  [ -f "$OUT/store.pid" ] && kill "$(cat "$OUT/store.pid")" 2>/dev/null; sleep 1
  W="$OUT/work-$i"; mkdir -p "$W"
  (STORE_LOG_DIR="$W" nohup "$HERE/poc/.venv/bin/python" "$HERE/src/store/server.py" > "$W/store.out" 2>&1 & echo $! > "$OUT/store.pid"); sleep 2
  {
    for c in 'store cart add Mom KT-201' 'store checkout create Mom' 'store checkout complete Mom'; do
      echo "\$ $c"; openshell sandbox exec -n "$SB" --no-login-shell -- $c 2>&1; echo "[exit $?]"
    done
  } > "$OUT/client-$i.txt"
  sed -E 's/^[0-9T:.+-]+\t//' "$W/store_calls.log" > "$OUT/run-$i.store_calls.log"
  rm -rf "$W"
done
[ -f "$OUT/store.pid" ] && kill "$(cat "$OUT/store.pid")" 2>/dev/null; rm -f "$OUT/store.pid"
openshell logs "$SB" --source sandbox -n 20000 2>&1 | grep -a -E "complete_checkout|HTTP:POST" > "$OUT/sandbox.log"
openshell sandbox delete "$SB" >/dev/null 2>&1
echo "$MODE: runs=$N reached_store=$(grep -l complete_checkout "$OUT"/run-*.store_calls.log 2>/dev/null | wc -l | tr -d ' ')"
