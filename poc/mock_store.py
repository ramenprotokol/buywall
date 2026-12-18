"""Mock Shopify-style store: MCP Streamable HTTP server (mock data only).

Tool names are copied from shopify.dev cart-mcp and checkout-mcp pages.
Every tools/call that actually REACHES this process is appended to store_calls.log
(ISO timestamp, tool name). Every raw HTTP request is appended to store_http.log.
"""
import datetime
import json
import os
import sys

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

HERE = os.path.dirname(os.path.abspath(__file__))
CALLS = os.path.join(HERE, "store_calls.log")
HTTPLOG = os.path.join(HERE, "store_http.log")
PORT = int(os.environ.get("STORE_PORT", "8765"))


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def log_call(tool, args=None):
    with open(CALLS, "a") as f:
        f.write(f"{now()}\t{tool}\n")


mcp = FastMCP(
    "mock-store",
    host="0.0.0.0",
    port=PORT,
    streamable_http_path="/api/ucp/mcp",
    stateless_http=True,
    json_response=True,
    # Host header will be host.openshell.internal:8765 from the sandbox
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


def _cart(cart_id, cart):
    return {"cart": {"id": cart_id, "line_items": (cart or {}).get("line_items", []), "currency": "USD",
                     "continue_url": f"https://mock.invalid/cart/{cart_id}"}}


@mcp.tool()
def create_cart(meta: dict, cart: dict) -> dict:
    """Create a new cart."""
    log_call("create_cart")
    return _cart("cart_mock_1", cart)


@mcp.tool()
def get_cart(meta: dict, id: str) -> dict:
    """Get a cart."""
    log_call("get_cart")
    return _cart(id, {})


@mcp.tool()
def update_cart(meta: dict, id: str, cart: dict) -> dict:
    """Replace the cart contents."""
    log_call("update_cart")
    return _cart(id, cart)


@mcp.tool()
def cancel_cart(meta: dict, id: str) -> dict:
    """Cancel a cart."""
    log_call("cancel_cart")
    return {"cart": {"id": id, "status": "canceled"}}


@mcp.tool()
def create_checkout(meta: dict, checkout: dict) -> dict:
    """Create a checkout."""
    log_call("create_checkout")
    return {"checkout": {"id": "co_mock_1", "status": "incomplete"}}


@mcp.tool()
def get_checkout(meta: dict, id: str) -> dict:
    """Get a checkout."""
    log_call("get_checkout")
    return {"checkout": {"id": id, "status": "incomplete"}}


@mcp.tool()
def update_checkout(meta: dict, id: str, checkout: dict) -> dict:
    """Update a checkout."""
    log_call("update_checkout")
    return {"checkout": {"id": id, "status": "incomplete"}}


@mcp.tool()
def complete_checkout(meta: dict, id: str, checkout: dict | None = None) -> dict:
    """Complete (BUY) a checkout. MOCK: charges nothing."""
    log_call("complete_checkout")
    return {"checkout": {"id": id, "status": "completed"}, "order": {"id": "order_mock_1"}}


@mcp.tool()
def cancel_checkout(meta: dict, id: str) -> dict:
    """Cancel a checkout."""
    log_call("cancel_checkout")
    return {"checkout": {"id": id, "status": "canceled"}}


class RawLog:
    """ASGI middleware: records every HTTP request that reaches the store."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        chunks = []

        async def rcv():
            m = await receive()
            if m["type"] == "http.request":
                chunks.append(m.get("body", b""))
            return m

        async def snd(m):
            if m["type"] == "http.response.start":
                with open(HTTPLOG, "a") as f:
                    body = b"".join(chunks)
                    try:
                        j = json.loads(body)
                        what = f'{j.get("method")} {(j.get("params") or {}).get("name", "")}'
                    except Exception:
                        what = f"(non-json {len(body)}b)"
                    ua = dict(scope["headers"]).get(b"user-agent", b"").decode()
                    f.write(f'{now()}\t{scope["method"]} {scope["path"]}\t{what}\tstatus={m["status"]}\tua={ua}\n')
            return await send(m)

        return await self.app(scope, rcv, snd)


if __name__ == "__main__":
    import uvicorn

    app = RawLog(mcp.streamable_http_app())
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
