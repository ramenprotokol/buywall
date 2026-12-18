"""Minimal stdlib MCP Streamable-HTTP client (runs on /usr/bin/python3.12 in the sandbox).

usage: mcp_client.py URL tool [tool ...]
Does initialize -> notifications/initialized -> tools/list -> tools/call for each tool.
Prints one parseable line per step.
"""
import json
import sys
import urllib.error
import urllib.request

URL = sys.argv[1]
TOOLS = sys.argv[2:]
PV = "2025-11-25"
sid = None


def post(payload, with_session=True):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if with_session and sid:
        h["Mcp-Session-Id"] = sid
        h["MCP-Protocol-Version"] = PV
    elif with_session:
        h["MCP-Protocol-Version"] = PV
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, dict(r.headers), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode()
    except Exception as e:  # connection-level failure
        return 0, {}, f"{type(e).__name__}: {e}"


def short(s, n=300):
    return " ".join(s.split())[:n]


def rpc(i, method, params):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params}


st, hd, body = post(rpc(1, "initialize", {"protocolVersion": PV, "capabilities": {},
                                          "clientInfo": {"name": "poc-client", "version": "0"}}), with_session=False)
sid = hd.get("Mcp-Session-Id") or hd.get("mcp-session-id")
print(f"STEP initialize http={st} body={short(body)}")
st, _, body = post({"jsonrpc": "2.0", "method": "notifications/initialized"})
print(f"STEP initialized http={st} body={short(body)}")
st, _, body = post(rpc(2, "tools/list", {}))
print(f"STEP tools/list http={st} body={short(body, 120)}")
for n, t in enumerate(TOOLS, start=10):
    args = {"meta": {"ucp-agent": {"profile": "https://agent.invalid/profile"}}, "id": "cart_mock_1",
            "cart": {"line_items": [{"quantity": 1, "item": {"id": "gid://mock/Variant/1"}}]},
            "checkout": {}}
    st, _, body = post(rpc(n, "tools/call", {"name": t, "arguments": args}))
    ok = st == 200 and '"error"' not in body and '"isError":true' not in body.replace(" ", "")
    print(f"CALL tool={t} http={st} ok={ok} body={short(body)}")
