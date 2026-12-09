"""場景框架、上課場景、玩家檔案的測試。全部不呼叫模型。"""
import pytest
from fastapi.testclient import TestClient

import scenes
import server
from ai.npc import find_tool_text, parse_reply, unbacked_claims
from engine.profile import Profile
from scenes import run_tool
from scenes.classroom.scene import QUESTIONS, lookup_handout_logic

CLASS = scenes.get("classroom")


def run(ctx, name, **args):
    return run_tool(ctx, CLASS, name, args)


# ---------- 上課：題目流程由程式控管 ----------
def test_bad_verdict_rejected():
    ctx = CLASS.new_context()
    assert run(ctx, "record_answer", verdict="great", note="").startswith("Rejected")
    assert ctx.attempts == [0, 0, 0]


def test_question_flow_and_grade():
    ctx = CLASS.new_context()                                    # 第 1 題一開始就開放
    assert "stays open" in run(ctx, "record_answer", verdict="partial", note="")
    assert "Hint for Q1" in run(ctx, "give_hint")
    r = run(ctx, "record_answer", verdict="partial", note="")    # 兩次就關，結果直接附上下一題
    assert "closed as partial" in r and QUESTIONS[1].text in r
    assert QUESTIONS[1].key_points not in r          # 不能先把下一題的評分重點給教授（他會直接講出答案）
    assert QUESTIONS[2].text in run(ctx, "record_answer", verdict="correct", note="")
    assert "stays open" in run(ctx, "record_answer", verdict="incorrect", note="")
    assert "last question" in run(ctx, "record_answer", verdict="incorrect", note="")
    assert ctx.finished
    out = CLASS.judge(ctx)
    assert out["grade"] == 50 and out["completed"] == 2 and out["hints"] == 1   # (0.5 + 1 + 0) / 3
    assert "Do NOT call" in run(ctx, "record_answer", verdict="correct", note="")  # 下課後不能再記分
    assert "From the handout" in run(ctx, "lookup_handout", query="green roof")    # 查講義還可以


def test_snapshot_shows_only_reached_questions():
    ctx = CLASS.new_context()
    items = CLASS.snapshot(ctx)["objectives"]["items"]
    assert QUESTIONS[0].text in items[0]["label"] and items[0]["active"]
    assert "……" in items[1]["label"] and "……" in items[2]["label"]
    assert CLASS.snapshot(ctx)["handout"]["sections"][0]["heading"].startswith("1.")
    run(ctx, "record_answer", verdict="correct", note="")
    items = CLASS.snapshot(ctx)["objectives"]["items"]
    assert items[0]["done"] and items[1]["active"] and QUESTIONS[1].text in items[1]["label"]


def test_handout_lookup():
    assert "asphalt" in lookup_handout_logic("why are cities hotter")
    assert "not in today's handout" in lookup_handout_logic("quantum physics")


def test_classroom_guardrails():
    ctx = CLASS.new_context()
    assert unbacked_claims(ctx, "That's exactly right! Well done.", CLASS.claims) == ["record_answer"]
    assert unbacked_claims(ctx, "Here's a little hint: look at section 2.", CLASS.claims) == ["give_hint"]
    assert unbacked_claims(ctx, "Take your time.", CLASS.claims) == []
    # 實測漏掉的句子：誇了答案就下課，卻沒記分
    assert unbacked_claims(ctx, "Great! Planting more trees would indeed help. Let's close this class.",
                           CLASS.claims) == ["record_answer"]
    assert unbacked_claims(ctx, "Great question! Let me check the handout.", CLASS.claims) == []
    assert find_tool_text('give_hint()', list(CLASS.logic())) == [("give_hint", {})]
    assert parse_reply("[happy] Professor Grant: Good job!", CLASS.npc).line == "Good job!"


def test_brief_never_leaks_future_questions():
    ctx = CLASS.new_context()
    brief = CLASS.brief(ctx)
    assert QUESTIONS[0].key_points in brief and QUESTIONS[1].text not in brief


# ---------- 玩家檔案 ----------
def test_profile_apply_and_persist(tmp_path):
    p = Profile(tmp_path / "p.json")
    d = p.apply({"money": -19.02, "energy": -10, "english": {"fluency": 2}, "relationships": {"Maya": 1},
                 "grade": {"ENV 101": 83}, "vocab_new": ["aisle", "Aisle", "receipt"]},
                {"scene": "supermarket", "title": "x", "completed": 6, "total": 6})
    assert d["vocab_new"] == ["aisle", "receipt"]
    p.apply({"vocab_new": ["AISLE", "shade"]}, {"scene": "classroom", "title": "y", "completed": 1, "total": 3})
    q = Profile(tmp_path / "p.json").view()           # 重新讀檔
    assert q["money"] == 100.98 and q["energy"] == 90 and q["english"]["fluency"] == 2
    assert q["relationships"] == {"Maya": 1} and q["grades"] == {"ENV 101": [83]}
    assert [w.lower() for w in q["vocab"]].count("aisle") == 1 and "shade" in q["vocab"]
    assert q["week"] == 1 and len(q["history"]) == 2


def test_energy_gates_scenes_and_end_day(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.apply({"energy": -95}, {"scene": "x", "title": "x", "completed": 0, "total": 0})
    cards = {c["id"]: c for c in (s.card(p) for s in scenes.all_scenes())}
    assert not cards["classroom"]["available"] and "體力" in cards["classroom"]["reason"]
    p.end_day(chance=0)  # 不觸發突發事件
    assert p.data["day"] == 2 and p.data["energy"] == 100
    cards = [s.card(p) for s in scenes.all_scenes() if s.visible(p) and s.id not in ("midterm", "final", "date")]  # 約會要先和同學變熟
    assert all(c["available"] or c["reason"].startswith("課表") for c in cards)       # 第 2 天星期二：體力回滿，只剩課表限制
    assert {c["id"] for c in cards if not c["available"]} == {"classroom", "party"}


def test_supermarket_budget_comes_from_wallet(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.data["money"] = 10.0
    ctx = scenes.get("supermarket").new_context(p)
    assert ctx.budget == 10.0 and CLASS.snapshot(CLASS.new_context())["wallet"] is None


# ---------- WebSocket：選單、開始、結束今天（不呼叫模型） ----------
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "profile", Profile(tmp_path / "p.json"))
    monkeypatch.setattr(server.tts, "warm", lambda *a, **k: None)
    with TestClient(server.app) as c:
        yield c


def test_menu_start_classroom_and_end(client):
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "menu"})
        m = ws.receive_json()
        assert m["type"] == "menu" and [s["id"] for s in m["scenes"]] == ["supermarket", "classroom", "midterm", "final", "cafe", "party", "groupwork", "date"]
        ws.send_json({"type": "start", "scene": "classroom", "provider": "ollama", "voice_on": False})
        intro, st, greet = ws.receive_json(), ws.receive_json(), ws.receive_json()
        assert intro["type"] == "scene" and intro["npc"] == "Professor Grant" and intro["end_label"].startswith("下課")
        assert st["type"] == "state" and st["handout"] and st["wallet"] is None
        assert greet["type"] == "clerk" and greet["speaker"] == "Professor Grant"
        ws.send_json({"type": "end"})
        assert ws.receive_json()["type"] == "evaluating"
        r = ws.receive_json()
        assert r["type"] == "result" and r["scene"] == "classroom" and r["score"] is None
        assert r["profile_delta"]["energy"] == -15 and r["profile"]["energy"] == 85
        assert "grade" not in r["profile_delta"]   # 沒回答任何問題就不記成績
        ws.send_json({"type": "end_day"})
        assert ws.receive_json()["profile"]["day"] == 2


def test_start_rejected_without_energy(client):
    server.profile.data["energy"] = 5
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "start", "scene": "classroom", "provider": "ollama"})
        m = ws.receive_json()
        assert m["type"] == "error" and "體力" in m["message"]


def test_more_claims_and_unknown_tags():
    ctx = CLASS.new_context()
    assert unbacked_claims(ctx, "Exactly! Trees help cool the air.", CLASS.claims) == ["record_answer"]
    assert parse_reply('[correct "Exactly!"] Trees help.', CLASS.npc).line == "Trees help."
    r = parse_reply("[thankful] You're welcome!", CLASS.npc)
    assert (r.emotion, r.line) == ("neutral", "You're welcome!")
