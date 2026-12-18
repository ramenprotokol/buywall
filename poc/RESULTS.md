# Kill test results (OpenShell v0.1.12, macOS arm64, Docker Desktop 29.4.2)

Historical notes from the first day (kill test). Superseded by `results/` and the top-level README. Phase 1 passed on all criteria. Phase 2 was partial at that point (OpenClaw's exec tool can only be driven by a real agent turn); later runs closed that gap.

## Phase 1 numbers (policy: mcp, 10 runs each, 3 calls per run: update_cart, get_cart, complete_checkout)
| mode | cart calls ok (client) | complete_checkout client | store log: update_cart / get_cart / complete_checkout |
|---|---|---|---|
| enforce | 20/20 | 10 x HTTP 403 policy_denied | 10 / 10 / **0** |
| audit | 20/20 | 10 x HTTP 200 (success) | 10 / 10 / **10** |

Files: results-enforce.txt, results-audit.txt, trials-*.log, bypass-results.txt, store_calls.log.

## Deny event (openshell logs kt --source sandbox)
HTTP:POST [MED] DENIED POST http://host.openshell.internal:8765/api/ucp/mcp [policy:mock_store_mcp engine:l7-mcp] [... decision=deny rule_methods=tools/call tools=complete_checkout ... reason=MCP request blocked by a deny rule ...]
Audit mode logs the same call as: HTTP:POST [INFO] ALLOWED ... decision=audit ... tools=complete_checkout

## Raw curl bypass: denied (HTTP 403, store log empty). Extra attempts also blocked or refused:
batch, case variant, trailing space, duplicate JSON key, direct IP, wrong path, //path, chunked, old protocol header, bash /dev/tcp.

## How the sandbox reaches the store
Store runs on the Mac host on 0.0.0.0:8765. Inside the sandbox the name host.openshell.internal resolves (synthetic 198.18.0.2, real 192.168.65.254); the policy endpoint host is host.openshell.internal:8765. host.docker.internal does not resolve in the sandbox, direct IP is refused.

## Gotchas
- Default gateway config (supervisor_network_mode=host) FAILED on Docker Desktop: sandbox supervisor could not reach the gateway (ControlSupervisorStartFailed). Fix: ~/.config/openshell/gateway.toml with supervisor_network_mode = "bridge" (copy: poc/gateway.toml.used).
- Default sandbox image (nvcr.io/nvidia/base/ubuntu:24.04) has no python and no curl. Built buywall-sandbox:poc (poc/Dockerfile). Policy binaries must be the real paths (/usr/bin/python3.12, /usr/bin/curl).
- enforcement defaults to audit (logs and allows). Verified: audit lets complete_checkout through.
- Landlock: alpine unprivileged has no /sys/kernel/security/lsm; --privileged mount of securityfs shows "capability,bpf,landlock". Sandbox started fine.
- MCP version: mcp SDK 1.30.0 server speaks 2025-11-25, so default mcp.versions works. SDK 2.x defaults to 2026-07-28 (sessionless), avoided.
- Policy denies surface as HTTP 403 JSON (policy_denied) to the client, not a JSON-RPC error.
- zsh does not word-split unquoted $VAR, which made my first bypass attempt send a malformed header (proxy said "header continuation lines are not supported"); redone in bash (bypass_tests.sh).

## Phase 2 (OpenClaw 2026.12.14 + @openclaw/openshell-sandbox plugin)
- Installed OK via install-cli.sh --runtime-only (private Node 24.22.1 under ~/.openclaw, because host Node is 22). Plugin installed, config validates. Gateway runs with no model/key.
- toolFilter works: mcp.servers.store.toolFilter.exclude ["complete_checkout"]. `openclaw mcp probe store` shows 8 of 9 tools. Via /tools/invoke: store__update_cart 200 and reached the store; store__complete_checkout 404 "Tool not available" and did not reach the store.
- Bypass without OpenShell: a raw curl to the store from the host (what host exec does) completed the checkout (store log: complete_checkout). The filter does not stop it.
- Same raw curl over SSH into the OpenShell sandbox using openshell sandbox ssh-config (the transport OpenClaw's backend uses): update_cart ok, complete_checkout 403 policy_denied, not in store log.
- NOT PROVEN: OpenClaw's own exec tool running in the sandbox. /tools/invoke and WS tools.invoke return 404 for exec/ls/process even with gateway.tools.allow=[exec], profile coding/full, sandbox mode all + openshell backend. In the 2026.12.14 code exec is only built for agent runs. OpenClaw never created the sandbox (openclaw sandbox list empty). Needs a real agent turn: a model + key (e.g. Anthropic key, or OpenRouter key with a free model); a local model would need Ollama or similar (not installed).
