"""超市場景：店員 Maya，5 個工具，資料都在 SQLite。規則邏輯在 engine/tools.py。"""
import re
from typing import Annotated

from pydantic import Field
from ai.npc import RunContextWrapper

from ai.npc import tool
from engine import db, state
from engine.profile import english_delta
from engine.tools import LOGIC, GameContext
from scenes.base import SceneDef, run_tool

Qty = Annotated[int, Field(ge=1, le=20, description=(
    "Number of PACKAGES as the store sells them (see the product's unit). "
    "Eggs are sold 'a dozen' per package, so 'a dozen eggs' = 1. "
    "Apples are sold 'each', so 'three apples' = 3."))]


@tool
def find_product(ctx: RunContextWrapper[GameContext], query: str) -> str:
    """Look up a product by English name or synonym. Returns aisle, price, unit (package size) and stock.

    Args:
        query: Product name in English, e.g. "milk" or "scallions".
    """
    return run_tool(ctx.context, SCENE, "find_product", {"query": query})


@tool
def add_to_cart(ctx: RunContextWrapper[GameContext], product_name: str, quantity: Qty) -> str:
    """Put an item into the customer's basket. Call it as soon as the customer clearly says they want it.

    Args:
        product_name: Product name, ideally the exact name from find_product.
        quantity: Number of packages (see unit), 1 to 20.
    """
    return run_tool(ctx.context, SCENE, "add_to_cart", {"product_name": product_name, "quantity": quantity})


@tool
def remove_from_cart(ctx: RunContextWrapper[GameContext], product_name: str, quantity: Qty) -> str:
    """Take an item out of the customer's basket.

    Args:
        product_name: Product name.
        quantity: Number of packages to remove.
    """
    return run_tool(ctx.context, SCENE, "remove_from_cart", {"product_name": product_name, "quantity": quantity})


@tool
def view_cart(ctx: RunContextWrapper[GameContext]) -> str:
    """Show what is in the basket and the current total."""
    return run_tool(ctx.context, SCENE, "view_cart", {})


@tool
def checkout(ctx: RunContextWrapper[GameContext]) -> str:
    """Charge the customer for everything in the basket. Only call when the customer asks to pay."""
    return run_tool(ctx.context, SCENE, "checkout", {})


class Supermarket(SceneDef):
    id = "supermarket"
    icon = "🛒"
    energy_cost = 10
    player_role = "the customer"
    readonly_tools = ("find_product", "view_cart")
    claims = {
        "add_to_cart": re.compile(r"\b(adding|added|i'?ll add|i will add|let me add|let'?s add|putting .{0,30}\b(in|into) your (cart|basket))\b", re.I),
        "remove_from_cart": re.compile(r"\b(removing|removed|i'?ll remove|let me remove|taking .{0,30}\bout)\b", re.I),
        "checkout": re.compile(r"\b(you paid|payment (is )?(complete|successful)|here'?s your receipt|let me (check (you )?out|process|ring)|i'?ll (process|ring)|processing your payment)\b", re.I),
    }

    def tools(self):
        return [find_product, add_to_cart, remove_from_cart, view_cart, checkout]

    def logic(self):
        return LOGIC

    def new_context(self, profile=None) -> GameContext:
        budget = db.START_MONEY if profile is None else max(0.0, min(db.START_MONEY, profile.data["money"]))
        ctx = GameContext(conn=db.connect(budget=budget))
        ctx.budget = budget
        return ctx

    def brief(self, ctx) -> str:
        return state.brief(ctx.conn)

    def snapshot(self, ctx) -> dict:
        legacy = state.snapshot(ctx.conn, ctx.checked_out)
        rows, total = legacy["cart"], legacy["total"]
        items = [{"label": i["label"], "done": i["done"], "active": i["in_cart"] >= i["need"] and not i["done"],
                  "note": "✅" if i["done"] else (f"🛒 {i['in_cart']}/{i['need']}" if i["in_cart"] else "")}
                 for i in legacy["list"]]
        return {**legacy,
                "objectives": {"title": "購物清單 Shopping list", "items": items},
                "wallet": legacy["money"],
                "panel": {"title": "購物車 Cart", "empty": "購物車是空的 Cart is empty", "total": f"${total:.2f}",
                          "rows": [{"label": f"{r['qty']} x {r['name']}", "value": f"${r['line_total']:.2f}"} for r in rows]},
                "handout": None, "finished": ctx.checked_out}

    def judge(self, ctx) -> dict:
        r = state.judge(ctx.conn)
        items = [{"label": i["label"], "ok": i["ok"], "note": f"{i['bought']}/{i['need']}"} for i in r["items"]]
        return {**r, "items": items, "summary_line": f"買到 {r['completed']}/{r['total_items']} 樣，剩下 ${r['money_left']:.2f}"}

    def profile_delta(self, ctx, outcome, score) -> dict:
        spent = round(ctx.budget - outcome["money_left"], 2)
        delta = {"money": -spent, "energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", [])}
        polite = (score or {}).get("politeness", 0) >= 0
        if outcome["completed"] == outcome["total_items"] and polite:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Supermarket()
