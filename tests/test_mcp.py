"""MCP server（mcp_server.py）：用 MCP Client 在同一個 process 連線，走真的協定。Claude 是假的。"""
import asyncio
import json
from pathlib import Path

import pytest
from mcp.client.client import Client

import mcp_server as M

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def fresh_sessions():
    M._sessions.clear()
    yield
    M._sessions.clear()


def run(coro_fn):
    async def go():
        async with Client(M.server) as c:
            return await coro_fn(c)
    return asyncio.run(go())


def data(r):
    assert not r.is_error, r.content[0].text
    return r.structured_content.get("result", r.structured_content) if r.structured_content else \
        json.loads(r.content[0].text)


def test_lists_tools_and_resources():
    async def go(c):
        tools = {t.name for t in (await c.list_tools()).tools}
        templates = {t.uri_template for t in (await c.list_resource_templates()).resource_templates}
        return tools, templates
    tools, templates = run(go)
    assert tools == {"list_scenes", "start_scene", "say", "end_scene", "scene_tools", "use_scene_tool"}
    assert templates == {"game://scenes/{scene_id}/skill", "game://scenes/{scene_id}/handout"}


def test_list_scenes_and_scene_tools():
    async def go(c):
        return data(await c.call_tool("list_scenes", {})), data(await c.call_tool("scene_tools",
                                                                               {"scene_id": "supermarket"}))
    scenes, tools = run(go)
    ids = {s["id"] for s in scenes}
    assert {"supermarket", "clinic", "party", "date", "dorm"} <= ids
    assert {t["name"] for t in tools} == {"find_product", "add_to_cart", "remove_from_cart", "view_cart", "checkout"}
    assert all("input_schema" in t for t in tools)


def test_play_a_scene_without_touching_saves(claude, monkeypatch):
    saves = ROOT / "saves"
    before = sorted(saves.iterdir()) if saves.exists() else []

    def handler(kw):
        if kw["messages"][-1]["role"] == "system":
            return [("tool", "find_product", {"query": "milk"})]
        if "fluency" in str(kw.get("system", "")) or "politeness" in str(kw.get("system", "")):
            return {"fluency": 2, "politeness": 2, "accuracy": 2, "vocab": [], "tips": [], "summary": "好"}
        return "[happy] Milk is in aisle 3."
    claude.handler = handler

    async def go(c):
        start = data(await c.call_tool("start_scene", {"scene_id": "supermarket"}))
        said = data(await c.call_tool("say", {"session_id": start["session_id"], "text": "Where is the milk?"}))
        end = data(await c.call_tool("end_scene", {"session_id": start["session_id"]}))
        again = await c.call_tool("say", {"session_id": start["session_id"], "text": "Hello?"})
        return start, said, end, again
    start, said, end, again = run(go)
    assert start["session_id"].startswith("supermarket-") and start["greeting"]["speaker"] == "Maya"
    assert "objectives" in start["screen"] and "<current_state>" not in json.dumps(start["screen"])
    assert said["replies"][0]["line"] == "Milk is in aisle 3." and said["npc_tools"][0]["name"] == "find_product"
    assert "summary_line" in end and "usage" in end
    assert again.is_error and "No session" in again.content[0].text          # 錯誤訊息傳得到客戶端
    assert (sorted(saves.iterdir()) if saves.exists() else []) == before      # 沙盒：不寫存檔


def test_use_scene_tool_goes_through_the_game_rules():
    async def go(c):
        sid = data(await c.call_tool("start_scene", {"scene_id": "supermarket"}))["session_id"]
        ok = data(await c.call_tool("use_scene_tool", {"session_id": sid, "name": "add_to_cart",
                                                         "arguments": {"product_name": "Whole Milk", "quantity": 1}}))
        bad = data(await c.call_tool("use_scene_tool", {"session_id": sid, "name": "add_to_cart",
                                                          "arguments": {"product_name": "Whole Milk", "quantity": "lots"}}))
        missing = await c.call_tool("use_scene_tool", {"session_id": sid, "name": "rm_rf"})
        return ok, bad, missing
    ok, bad, missing = run(go)
    assert not ok["is_error"] and ok["result"].startswith("Added 1") and "1 in cart" in ok["result"]
    assert bad["is_error"] and "Invalid arguments" in bad["result"]              # pydantic 驗證，和 NPC 一樣
    assert missing.is_error and "no tool" in missing.content[0].text


def test_errors_and_session_limit(monkeypatch):
    monkeypatch.setattr(M, "MAX_SESSIONS", 2)

    async def go(c):
        bad = await c.call_tool("start_scene", {"scene_id": "nope"})
        for _ in range(2):
            data(await c.call_tool("start_scene", {"scene_id": "clinic"}))
        full = await c.call_tool("start_scene", {"scene_id": "clinic"})
        return bad, full
    bad, full = run(go)
    assert bad.is_error and "Unknown scene" in bad.content[0].text
    assert full.is_error and "Too many" in full.content[0].text


def test_resources():
    async def go(c):
        skill = await c.read_resource("game://scenes/clinic/skill")
        handout = await c.read_resource("game://scenes/clinic/handout")
        return skill.contents[0].text, json.loads(handout.contents[0].text)
    skill, handout = run(go)
    assert "Dr. Priya Patel" in skill and "<role>" in skill
    assert "ibuprofen" in json.dumps(handout)
