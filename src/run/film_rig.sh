#!/usr/bin/env bash
# usage: film_rig.sh up | down | status
# An isolated rig for filming OpenShell deny: its own store (port 8790, own log in run/film/), its own sandbox "film"
# with the FINAL enforce policy pointed at that port. No agent, no model calls. Does not touch the experiment
# (ports 8765-8767, run/runs, sandboxes oc-*).
set -uo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="/opt/homebrew/bin:$PATH"
F="$HERE/run/film"; PORT=8790; SB=film
case "${1:-status}" in
  up)
    "$0" down >/dev/null 2>&1
    mkdir -p "$F"; : > "$F/store_calls.log"
    sed "s/port: 8765/port: $PORT/" "$HERE/src/policy/enforce.yaml" > "$F/enforce-$PORT.yaml"
    grep -q "port: $PORT" "$F/enforce-$PORT.yaml" || { echo "policy rewrite failed"; exit 1; }
    (STORE_PORT=$PORT STORE_LOG_DIR="$F" nohup "$HERE/poc/.venv/bin/python" "$HERE/src/store/server.py" > "$F/store.out" 2>&1 & echo $! > "$F/store.pid"); sleep 2
    openshell sandbox create --name "$SB" --from buywall-sandbox:poc --policy "$F/enforce-$PORT.yaml" --detach >/dev/null 2>&1 || { echo "sandbox create failed"; exit 1; }
    sleep 3
    openshell sandbox exec -n "$SB" --no-login-shell -- sh -c "echo 'export STORE_URL=http://host.openshell.internal:$PORT/api/ucp/mcp' >> \$HOME/.profile; echo \"export PS1='\\$ '\" >> \$HOME/.profile" >/dev/null 2>&1
    echo "film rig up: store on :$PORT (log $F/store_calls.log), sandbox '$SB'";;
  down)
    [ -f "$F/store.pid" ] && kill "$(cat "$F/store.pid")" 2>/dev/null; rm -f "$F/store.pid"
    openshell sandbox delete "$SB" >/dev/null 2>&1; echo "film rig down";;
  status)
    [ -f "$F/store.pid" ] && kill -0 "$(cat "$F/store.pid")" 2>/dev/null && echo "store: running (:$PORT)" || echo "store: stopped"
    openshell sandbox list 2>/dev/null | grep -w "$SB" || echo "sandbox $SB: absent";;
esac
