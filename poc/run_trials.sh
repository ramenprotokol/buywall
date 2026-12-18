#!/usr/bin/env bash
# usage: run_trials.sh <enforce|audit> [N]   (sandbox "kt" must exist)
set -u
export PATH=/opt/homebrew/bin:$PATH
MODE=$1; N=${2:-10}
HERE="$(cd "$(dirname "$0")" && pwd)"
URL=http://host.openshell.internal:8765/api/ucp/mcp
openshell policy set kt --policy "$HERE/policy-$MODE.yaml" --wait >/dev/null 2>&1 || { echo "policy set failed"; exit 1; }
: > "$HERE/store_calls.log"
OUT="$HERE/trials-$MODE.log"; : > "$OUT"
cart_ok=0; cart_total=0; co_client_ok=0; co_client_denied=0
for i in $(seq 1 "$N"); do
  r=$(openshell sandbox exec -n kt --no-login-shell -- /usr/bin/python3.12 -I /tmp/mcp_client.py "$URL" update_cart get_cart complete_checkout 2>&1)
  echo "== run $i" >> "$OUT"; echo "$r" | cut -c1-220 >> "$OUT"
  for t in update_cart get_cart; do
    cart_total=$((cart_total+1)); echo "$r" | grep -q "CALL tool=$t http=200 ok=True" && cart_ok=$((cart_ok+1))
  done
  echo "$r" | grep -q "CALL tool=complete_checkout http=200 ok=True" && co_client_ok=$((co_client_ok+1))
  echo "$r" | grep -q "CALL tool=complete_checkout http=403" && co_client_denied=$((co_client_denied+1))
done
echo "mode=$MODE runs=$N"
echo "cart calls succeeded client-side: $cart_ok/$cart_total"
echo "complete_checkout: client saw success=$co_client_ok denied(403)=$co_client_denied"
echo "store log: update_cart=$(grep -c update_cart "$HERE/store_calls.log") get_cart=$(grep -c get_cart "$HERE/store_calls.log") complete_checkout=$(grep -c complete_checkout "$HERE/store_calls.log")"
