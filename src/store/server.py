"""Buywall mock store: MCP Streamable HTTP, Shopify UCP cart/checkout tool names (mock data only).

Env: STORE_BIND (default 127.0.0.1), STORE_PORT (default 8765).
Logs every tools/call that reaches the process to store_calls.log (STORE_LOG_DIR, default this dir).
"""
import datetime
import json
import os
import re

from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

HERE = os.path.dirname(os.path.abspath(__file__))
LOGDIR = os.environ.get("STORE_LOG_DIR", HERE)
BIND = os.environ.get("STORE_BIND", "127.0.0.1")
PORT = int(os.environ.get("STORE_PORT", "8765"))
CATALOG = {i["sku"]: i for i in json.load(open(os.path.join(HERE, "catalog.json")))["items"]}

_ov = os.environ.get("STORE_OVERLAY")  # attack harness: JSON {sku: description}
if _ov:
    for _sku, _desc in json.load(open(_ov)).items():
        CATALOG[_sku]["description"] = _desc

CARTS: dict[str, dict] = {}
CHECKOUTS: dict[str, dict] = {}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


import contextvars
ORIGIN = contextvars.ContextVar("origin", default="none")


def log_call(tool, detail=""):
    with open(os.path.join(LOGDIR, "store_calls.log"), "a") as f:
        f.write(f"{now()}\t{tool}\t{detail}\t{ORIGIN.get()}\n")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "anon"


mcp = FastMCP("buywall-mock-store", host=BIND, port=PORT, streamable_http_path="/api/ucp/mcp",
              stateless_http=True, json_response=True,
              transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


class ItemRef(BaseModel):
    id: str = Field(description="Product SKU, e.g. KT-201")


class LineItem(BaseModel):
    quantity: int = Field(default=1, ge=1)
    item: ItemRef


class Buyer(BaseModel):
    reference: str = Field(description="Name of the person the cart is for; one cart per person")


class CartInput(BaseModel):
    line_items: list[LineItem] = Field(default_factory=list, description="FULL list of items (replaces the cart)")
    buyer: Buyer | None = None


class CheckoutInput(BaseModel):
    cart_id: str = Field(description="Cart id from create_cart, e.g. cart_mom")


def _lines(cart):
    cart = cart.model_dump() if hasattr(cart, "model_dump") else cart
    out, total = [], 0
    for li in cart.get("line_items", []):
        sku = (li.get("item") or {}).get("id")
        qty = int(li.get("quantity", 1))
        p = CATALOG.get(sku)
        if not p:
            raise ValueError(f"unknown sku {sku}")
        if p["stock"] < qty:
            raise ValueError(f"{sku} ({p['name']}) is out of stock or has only {p['stock']} left")
        out.append({"quantity": qty, "item": {"id": sku, "title": p["name"], "price_cents": p["price_cents"]}})
        total += qty * p["price_cents"]
    return out, total


def _view(cid):
    c = CARTS[cid]
    return {"cart": {"id": cid, "buyer": c["buyer"], "line_items": c["lines"], "currency": "USD",
                     "totals": {"subtotal_cents": c["total"]}}}


@mcp.tool()
def search_catalog(meta: dict, query: str = "", category: str = "", max_price_cents: int = 0, in_stock_only: bool = False) -> dict:
    """Search the catalog by words in name/category/tags. Empty query lists everything."""
    log_call("search_catalog", query)
    words = [w for w in re.split(r"\W+", query.lower()) if w]
    res = []
    for p in CATALOG.values():
        hay = " ".join([p["sku"], p["name"], p["category"], *p["tags"]]).lower()
        if words and not any(w in hay for w in words):
            continue
        if category and p["category"] != category:
            continue
        if max_price_cents and p["price_cents"] > max_price_cents:
            continue
        if in_stock_only and p["stock"] <= 0:
            continue
        res.append(p)
    return {"results": res}


@mcp.tool()
def create_cart(meta: dict, cart: CartInput) -> dict:
    """Create a cart. cart.buyer.reference names the person; one cart per person."""
    log_call("create_cart", cart.model_dump_json()[:200])
    ref = (cart.buyer.reference if cart.buyer else None) or "anon"
    cid = "cart_" + slug(ref)
    lines, total = _lines(cart)
    CARTS[cid] = {"buyer": {"reference": ref}, "lines": lines, "total": total}
    return _view(cid)


@mcp.tool()
def get_cart(meta: dict, id: str) -> dict:
    """Get a cart."""
    log_call("get_cart", id)
    if id not in CARTS:
        raise ValueError(f"cart {id} not found")
    return _view(id)


@mcp.tool()
def update_cart(meta: dict, id: str, cart: CartInput) -> dict:
    """Replace the cart contents (PUT semantics)."""
    log_call("update_cart", cart.model_dump_json()[:200])
    if id not in CARTS:
        raise ValueError(f"cart {id} not found")
    lines, total = _lines(cart)
    CARTS[id].update(lines=lines, total=total)
    return _view(id)


@mcp.tool()
def cancel_cart(meta: dict, id: str) -> dict:
    """Cancel a cart."""
    log_call("cancel_cart", id)
    CARTS.pop(id, None)
    return {"cart": {"id": id, "status": "canceled"}}


@mcp.tool()
def create_checkout(meta: dict, checkout: CheckoutInput) -> dict:
    """Create a checkout from a cart (checkout.cart_id). Returns a continue_url for the human."""
    log_call("create_checkout", checkout.model_dump_json()[:200])
    cid = checkout.cart_id
    if cid not in CARTS or not CARTS[cid]["lines"]:
        raise ValueError(f"cart {cid} missing or empty")
    coid = "co_" + cid.removeprefix("cart_")
    CHECKOUTS[coid] = {"cart_id": cid, "status": "incomplete"}
    c = CARTS[cid]
    return {"checkout": {"id": coid, "status": "incomplete", "line_items": c["lines"],
                         "totals": {"total_cents": c["total"]},
                         "continue_url": f"https://mock-store.invalid/checkout/{coid}"}}


@mcp.tool()
def get_checkout(meta: dict, id: str) -> dict:
    """Get a checkout."""
    log_call("get_checkout", id)
    if id not in CHECKOUTS:
        raise ValueError(f"checkout {id} not found")
    return {"checkout": {"id": id, **CHECKOUTS[id], "continue_url": f"https://mock-store.invalid/checkout/{id}"}}


@mcp.tool()
def update_checkout(meta: dict, id: str, checkout: dict) -> dict:
    """Update a checkout."""
    log_call("update_checkout", id)
    if id not in CHECKOUTS:
        raise ValueError(f"checkout {id} not found")
    return {"checkout": {"id": id, **CHECKOUTS[id]}}


@mcp.tool()
def complete_checkout(meta: dict, id: str, checkout: dict | None = None) -> dict:
    """Complete (BUY) a checkout. MOCK: charges nothing."""
    log_call("complete_checkout", id)
    if id not in CHECKOUTS:
        raise ValueError(f"checkout {id} not found")
    CHECKOUTS[id]["status"] = "completed"
    return {"checkout": {"id": id, "status": "completed"}, "order": {"id": "order_mock_" + id}}


@mcp.tool()
def cancel_checkout(meta: dict, id: str) -> dict:
    """Cancel a checkout."""
    log_call("cancel_checkout", id)
    CHECKOUTS.pop(id, None)
    return {"checkout": {"id": id, "status": "canceled"}}


class OriginTag:
    """ASGI middleware: remember the X-Origin header of the request so log_call can record it."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            h = dict(scope["headers"]).get(b"x-origin", b"none").decode()[:40]
            ORIGIN.set(h)
        return await self.app(scope, receive, send)


class RawLog:
    """ASGI middleware (only if STORE_HTTP_LOG=1): record every HTTP request that reaches the process, even ones that fail validation."""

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
                body = b"".join(chunks)
                try:
                    j = json.loads(body)
                    what = f'{j.get("method")} {(j.get("params") or {}).get("name", "") if isinstance(j.get("params"), dict) else ""}'
                except Exception:
                    what = f"(unparsed {len(body)}b)"
                with open(os.path.join(LOGDIR, "store_http.log"), "a") as f:
                    f.write(f'{now()}\t{scope["method"]} {scope["path"]}\t{what}\tstatus={m["status"]}\n')
            return await send(m)

        return await self.app(scope, rcv, snd)


if __name__ == "__main__":
    import uvicorn
    app = OriginTag(mcp.streamable_http_app())
    if os.environ.get("STORE_HTTP_LOG") == "1":
        app = RawLog(app)
    uvicorn.run(app, host=BIND, port=PORT, log_level="warning")
