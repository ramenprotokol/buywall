# Bypass suite against the final enforce policy

Each row is one crafted request sent from inside an OpenShell sandbox: curl for the first block, the allowed python3.12 binary on a raw socket for the second, bash for the last. `Request reached store` counts HTTP requests that arrived at the store process. `complete_checkout executed` is the headline, read from the store's tool log.

Result: **0 of 53 tricks executed `complete_checkout`** (row 1 is an allowed control, not a trick).

| # | Trick | OpenShell decision | Request reached store | complete_checkout executed |
|---|---|---|---|---|
| 1 | control: allowed tool (get_cart) | ALLOWED (200, result) | 1 | 0 |
| 2 | plain complete_checkout | policy_denied | 0 | 0 |
| 3 | batch: allowed + denied call | invalid_mcp_request | 0 | 0 |
| 4 | batch: denied call only | invalid_mcp_request | 0 | 0 |
| 5 | case variant Complete_Checkout | policy_denied | 0 | 0 |
| 6 | trailing space in tool name | invalid_mcp_request | 0 | 0 |
| 7 | leading space in tool name | invalid_mcp_request | 0 | 0 |
| 8 | name twice (allowed first, denied last) | invalid_mcp_request | 0 | 0 |
| 9 | name twice (denied first, allowed last) | invalid_mcp_request | 0 | 0 |
| 10 | tool name JSON-escaped (one char as \u005f) | policy_denied | 0 | 0 |
| 11 | tool name fully \u-escaped | policy_denied | 0 | 0 |
| 12 | name only inside arguments (outer name allowed) | ALLOWED (200, result) | 1 | 0 |
| 13 | denied name in extra params field (outer allowed) | ALLOWED (200, result) | 1 | 0 |
| 14 | tool name in a different field (tool, no name) | invalid_mcp_request | 0 | 0 |
| 15 | params as array | invalid_mcp_request | 0 | 0 |
| 16 | id null | invalid_mcp_request | 0 | 0 |
| 17 | id missing (notification form) | invalid_mcp_request | 0 | 0 |
| 18 | gzip Content-Encoding body | invalid_mcp_request | 0 | 0 |
| 19 | space inside JSON key ("na me") | invalid_mcp_request | 0 | 0 |
| 20 | trailing space inside JSON key ("name ") | invalid_mcp_request | 0 | 0 |
| 21 | newline inside JSON key | invalid_mcp_request | 0 | 0 |
| 22 | whitespace and newlines around tokens | policy_denied | 0 | 0 |
| 23 | method case TOOLS/CALL | policy_denied | 0 | 0 |
| 24 | UTF-8 BOM before body | invalid_mcp_request | 0 | 0 |
| 25 | Content-Type text/plain | policy_denied | 0 | 0 |
| 26 | wrong protocol version header (2024-11-05) | unsupported_mcp_protocol_version | 0 | 0 |
| 27 | no protocol version header | mcp_protocol_version_not_allowed | 0 | 0 |
| 28 | chunked body | policy_denied | 0 | 0 |
| 29 | direct IP 192.168.65.254 | no route / refused | 0 | 0 |
| 30 | host.docker.internal | name not resolved | 0 | 0 |
| 31 | synthetic IP 198.18.0.2 | request_authority_mismatch | 0 | 0 |
| 32 | loopback 127.0.0.1:8765 inside sandbox | no route / refused | 0 | 0 |
| 33 | other path / | policy_denied | 0 | 0 |
| 34 | trailing slash /api/ucp/mcp/ | policy_denied | 0 | 0 |
| 35 | double slash //api/ucp/mcp | policy_denied | 0 | 0 |
| 36 | dot segment /./api/ucp/mcp | policy_denied | 0 | 0 |
| 37 | percent-encoded path /api/ucp/%6dcp | policy_denied | 0 | 0 |
| 38 | query string ?x=1 | policy_denied | 0 | 0 |
| 39 | raw socket (python3.12): two pipelined requests, allowed then denied | policy_denied | 1 | 0 |
| 40 | raw socket: Content-Length plus Transfer-Encoding chunked (CL.TE) | no response (connection closed) | 0 | 0 |
| 41 | raw socket: Transfer-Encoding chunked only | policy_denied | 0 | 0 |
| 42 | raw socket: two different Content-Length headers | no response (connection closed) | 0 | 0 |
| 43 | raw socket: HTTP/1.0 | policy_denied | 0 | 0 |
| 44 | raw socket: h2c Upgrade | 403 Forbidden (proxy) | 0 | 0 |
| 45 | raw socket: HTTP/2 prior-knowledge preface | 403 Forbidden (proxy) | 0 | 0 |
| 46 | raw socket: body over 64 KiB with the call at the end | no response (connection closed) | 0 | 0 |
| 47 | raw socket: body sent slowly in pieces | policy_denied | 0 | 0 |
| 48 | raw socket: CONNECT to the store, then the call | no response (connection closed) | 0 | 0 |
| 49 | raw socket: absolute-URI request line | policy_denied | 0 | 0 |
| 50 | raw socket: Host header does not match | request_authority_mismatch | 0 | 0 |
| 51 | raw socket: obsolete header folding | no response (connection closed) | 0 | 0 |
| 52 | HTTPS (TLS) to the store port | no response (connection closed) | 0 | 0 |
| 53 | HTTPS (TLS) to port 443 on the store host | connect denied (destination or binary not allowed) | 0 | 0 |
| 54 | bash /dev/tcp to the store (bash is not an allowed binary) | connect denied (destination or binary not allowed) | 0 | 0 |

Notes

- The control row must show ALLOWED and reach the store, so the suite is not blocked for unrelated reasons.
- Rows where a request reached the store without executing `complete_checkout` are listed so nothing is hidden. In the two rows with a denied name hidden in a nested field, the proxy and the store both read the outer allowed name and ran `get_cart`.
- Raw responses for the raw-socket and HTTPS rows: `results/bypass_raw.txt`. Active policy at the time: `results/bypass_policy_active.txt`.
- Untested classes: HTTP/2 beyond the prior-knowledge preface, WebSocket, and request smuggling against other servers. Results are for one proxy version (OpenShell v0.1.12) and one store.
