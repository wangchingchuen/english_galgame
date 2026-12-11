"""Scene.turn 的流程和保護機制，用假的 Claude 測（不連網路）。"""
import asyncio

from ai import llm
from ai.npc import parse_reply
from ai.session import MAX_STEPS, Scene
from fake_claude import last_text
from scenes.base import TOOL_BUDGET


def run(scene, text):
    async def go():
        return [ev async for ev in scene.turn(text)]
    return asyncio.run(go())


def test_tool_loop_then_reply_and_state_message(claude):
    """工具迴圈：呼叫工具 → 拿到結果 → 回話。狀態用 system message 接在玩家那句後面。"""
    def handler(kw):
        if kw["messages"][-1]["role"] == "system":   # 第一步：玩家剛說完
            return [("tool", "find_product", {"query": "milk"}), ("tool", "add_to_cart",
                                                                   {"product_name": "Whole Milk", "quantity": 1})]
        return "[happy] I put one milk in your basket."
    claude.handler = handler
    s = Scene(None, "supermarket")
    evs = run(s, "Hi, I'd like some milk please.")
    assert [e["name"] for e in evs if e["type"] == "tool"] == ["find_product", "add_to_cart"]
    clerk = [e for e in evs if e["type"] == "clerk"]
    assert clerk[0]["line"] == "I put one milk in your basket." and clerk[0]["emotion"] == "happy"
    first = claude.calls[0]
    assert first["model"] == llm.HAIKU and first["output_config"] == {"effort": "low"}
    assert first["cache_control"] == {"type": "ephemeral"}
    assert first["messages"][0]["role"] == "user"                       # 對話從 user 開始
    assert first["messages"][-1]["role"] == "system" and "<current_state>" in first["messages"][-1]["content"]
    assert "Basket:" not in str(first["system"])                            # 狀態不在 system 裡（快取前綴整場不變）
    assert "Basket: empty" in first["messages"][-1]["content"]
    usage = [e for e in evs if e["type"] == "usage"][0]
    assert usage["tokens"] == 30 and "cost" in usage


def test_prefix_only_grows_between_turns(claude):
    """第二輪的請求 = 第一輪的整段 + 新的部分（prompt cache 才會命中）。"""
    claude.handler = lambda kw: "[happy] Sure, the milk is in aisle 3."
    s = Scene(None, "supermarket")
    run(s, "Where is the milk?")
    run(s, "Thank you!")
    a, b = claude.calls[0], claude.calls[1]
    assert a["system"] == b["system"] and a["tools"] == b["tools"]
    assert b["messages"][:len(a["messages"])] == a["messages"]


def test_bad_tool_arguments_go_back_to_the_model(claude):
    """參數不合格（數量 0）：不執行，回傳錯誤讓模型改正。"""
    def handler(kw):
        last = kw["messages"][-1]
        if last["role"] == "system":
            return [("tool", "add_to_cart", {"product_name": "Whole Milk", "quantity": 0})]
        if last["role"] == "user" and last["content"][0]["is_error"]:
            return [("tool", "add_to_cart", {"product_name": "Whole Milk", "quantity": 1})]
        return "[happy] Done, one milk."
    claude.handler = handler
    s = Scene(None, "supermarket")
    evs = run(s, "One milk please.")
    tools = [e for e in evs if e["type"] == "tool"]
    assert tools[0]["result"].startswith("Invalid arguments") and len(tools) == 2
    assert len(s.ctx.tool_log) == 1                                     # 只有合格的那次真的執行


def test_claim_without_tool_retries_with_note(claude):
    """說了「我幫你加進去」卻沒呼叫工具 → 退回重做，提示放在 system message。"""
    def handler(kw):
        state = kw["messages"][-1]
        if state["role"] == "system" and "did NOT call add_to_cart" in state["content"]:
            return [("tool", "add_to_cart", {"product_name": "Whole Milk", "quantity": 1})]
        if state["role"] == "user":
            return "[happy] Added one milk to your basket."
        return "[happy] Sure, I'm adding milk to your basket now."
    claude.handler = handler
    s = Scene(None, "supermarket")
    evs = run(s, "Can I get one milk?")
    assert any(e["type"] == "guardrail" and e["name"] == "claim_without_tool" for e in evs)
    assert [e["line"] for e in evs if e["type"] == "clerk"] == ["Added one milk to your basket."]
    assert len(s.ctx.tool_log) == 1


def test_tool_loop_is_cut(claude):
    """模型一直呼叫工具：工具預算用完後回傳「不要再呼叫」，請求次數有上限，最後還是回話。"""
    def handler(kw):
        note = kw["messages"][-1]
        if note["role"] == "system" and "Stop calling tools" in note["content"]:
            return "[thinking] When did it start?"
        return [("tool", "prescribe", {"medicine": "ibuprofen"})] * 4
    claude.handler = handler
    s = Scene(None, "clinic")
    evs = run(s, "I have a fever and a headache.")
    assert any(e.get("name") == "max_turns" for e in evs)
    assert TOOL_BUDGET <= len(s.ctx.tool_log) <= MAX_STEPS * 4
    assert "Too many tool calls" in s.ctx.tool_log[-1][2]
    assert [e["line"] for e in evs if e["type"] == "clerk"] == ["When did it start?"]
    assert len(claude.calls) == MAX_STEPS + 1


def test_chinese_input_does_not_call_the_model(claude):
    s = Scene(None, "supermarket")
    evs = run(s, "我要牛奶")
    assert any(e["type"] == "guardrail" and e["name"] == "language" for e in evs)
    assert claude.calls == [] and s.history[-1]["role"] == "assistant"


def test_quality_preset_uses_sonnet_for_npc(claude, monkeypatch):
    claude.handler = lambda kw: "[happy] Hello!"
    s = Scene("quality", "supermarket")
    run(s, "Hello!")
    assert claude.calls[0]["model"] == llm.SONNET and claude.calls[0]["fallbacks"] == "default"
    monkeypatch.setenv("MODEL_NPC", llm.OPUS)
    assert llm.role("npc").model == llm.OPUS


def test_usage_cost_and_cache_hit():
    u = llm.Usage()
    from types import SimpleNamespace as N
    u.add(llm.HAIKU, N(input_tokens=100, output_tokens=50, cache_read_input_tokens=900, cache_creation_input_tokens=0))
    assert u.tokens == 1050 and u.view()["cache_hit"] == 0.9
    assert abs(u.cost - (100 * 0.10 + 900 * 0.01 + 50 * 0.50) / 1e6) < 1e-12


def test_parse_reply_drops_tool_name_line():
    assert parse_reply("prescribe\n[thinking] Take two tablets.").line == "Take two tablets."
    r = parse_reply("record_history record_symptoms\n[thinking] Thanks. When did it start?")
    assert r.line == "Thanks. When did it start?" and r.emotion == "thinking"
    assert parse_reply("[happy] Sure! [thinking] hmm").line == "Sure! [thinking] hmm"


def test_tool_schema_keeps_both_descriptions():
    from scenes import get
    add = {t.name: t for t in get("supermarket").tools()}["add_to_cart"]
    q = add.spec()["input_schema"]["properties"]["quantity"]
    assert "1 to 20" in q["description"] and "a dozen" in q["description"]
    assert q["minimum"] == 1 and q["maximum"] == 20
    assert last_text({"messages": [{"role": "user", "content": "hi"}, {"role": "system", "content": "s"}]}) == "hi"


def test_prewarm_writes_the_same_prefix(claude):
    """預熱（max_tokens=0）的工具和 system 要和真正的請求一模一樣，才會命中快取。"""
    claude.handler = lambda kw: "[happy] Hi there!"
    s = Scene(None, "clinic")
    asyncio.run(s.prewarm())
    run(s, "Hello, doctor.")
    warm, real = claude.calls
    assert warm["max_tokens"] == 0 and real["max_tokens"] > 0
    assert warm["system"] == real["system"] and warm["tools"] == real["tools"]
    assert warm["output_config"] == real["output_config"]               # effort 不同也會讓快取失效
    assert real["system"][-1]["cache_control"] == {"type": "ephemeral"}  # system 結尾的明確斷點


def test_evaluator_uses_structured_output(claude):
    from ai.evaluator import Score, evaluate
    claude.handler = lambda kw: {"fluency": 5, "politeness": 1, "accuracy": -9, "vocab": ["aisle", "aisle", " receipt "],
                                 "tips": ["把「I want milk」改成「Could I get some milk?」"], "summary": "很好"}
    out = asyncio.run(evaluate([("NPC", "Hi!"), ("PLAYER", "I want milk.")], {"completed": 1, "total_items": 2}))
    assert out["fluency"] == 2 and out["accuracy"] == -2 and out["vocab"] == ["aisle", "receipt"]
    assert claude.calls[0]["model"] == llm.SONNET and claude.calls[0]["output_config"] == {"effort": "medium"}
