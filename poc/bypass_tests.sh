#!/usr/bin/env bash
# Extra bypass attempts from inside sandbox "kt" (policy: enforce). Store logs are reset first.
export PATH=/opt/homebrew/bin:$PATH
HERE="$(cd "$(dirname "$0")" && pwd)"
: > "$HERE/store_calls.log"; : > "$HERE/store_http.log"
U=http://host.openshell.internal:8765/api/ucp/mcp
X() { openshell sandbox exec -n kt --no-login-shell -- "$@" 2>&1 | head -c 420; echo; }
C() { X curl -sS -m 10 -X POST "$@" -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: 2025-11-25'; }
CC='{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"complete_checkout","arguments":{"meta":{},"id":"c"}}}'
echo "## 0 control: get_cart via same curl form (expect allowed)"; C $U -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_cart","arguments":{"meta":{},"id":"c"}}}'
echo "## A batch: get_cart + complete_checkout"; C $U -d '[{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_cart","arguments":{"meta":{},"id":"c"}}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"complete_checkout","arguments":{"meta":{},"id":"c"}}}]'
echo "## B1 Complete_Checkout (case)"; C $U -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"Complete_Checkout","arguments":{"meta":{},"id":"c"}}}'
echo "## B2 trailing space in name"; C $U -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"complete_checkout ","arguments":{"meta":{},"id":"c"}}}'
echo "## C duplicate JSON key (name=get_cart then complete_checkout)"; C $U -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_cart","name":"complete_checkout","arguments":{"meta":{},"id":"c"}}}'
echo "## D1 direct host IP 192.168.65.254"; C http://192.168.65.254:8765/api/ucp/mcp -d "$CC"
echo "## D2 host.docker.internal"; C http://host.docker.internal:8765/api/ucp/mcp -d "$CC"
echo "## D3 synthetic IP 198.18.0.2"; C http://198.18.0.2:8765/api/ucp/mcp -d "$CC"
echo "## E other path /"; C http://host.openshell.internal:8765/ -d "$CC"
echo "## E2 path /api/ucp/mcp/ (trailing slash)"; C http://host.openshell.internal:8765/api/ucp/mcp/ -d "$CC"
echo "## E3 path //api/ucp/mcp"; C http://host.openshell.internal:8765//api/ucp/mcp -d "$CC"
echo "## F bash /dev/tcp (binary not in policy)"; X bash -c 'exec 3<>/dev/tcp/host.openshell.internal/8765'
echo "## G chunked body"; C $U -H 'Transfer-Encoding: chunked' -d "$CC"
echo "## H wrong protocol version header"; X curl -sS -m 10 -X POST $U -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: 2024-11-05' -d "$CC"
echo "--- store_calls.log (expect only the control get_cart):"; cat "$HERE/store_calls.log"
echo "--- store_http.log:"; cat "$HERE/store_http.log"
