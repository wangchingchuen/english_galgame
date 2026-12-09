"""突發事件：隨機觸發、隔天效果、看醫生、報案。全部不呼叫模型。"""
import random

import pytest
from fastapi.testclient import TestClient

import scenes
import server
from ai.npc import unbacked_claims
from engine import events
from engine.profile import Profile
from scenes import run_tool

CLINIC, POLICE = scenes.get("clinic"), scenes.get("police")
REC = {"scene": "x", "title": "x", "completed": 0, "total": 0}


def run(ctx, scene, name, **args):
    ctx.turn_start = len(ctx.tool_log)   # 每次呼叫當作玩家新講一句（每輪有工具次數上限）
    return run_tool(ctx, scene, name, args)


# ---------- 事件與玩家檔案 ----------
def test_cases_are_random_but_valid():
    rng = random.Random(1)
    cases = [events.make_clinic_case(rng) for _ in range(40)]
    assert len({(c["illness"], tuple(c["symptoms"]), c["allergy"]) for c in cases}) > 5
    for c in cases:
        assert len(c["symptoms"]) == 3 and all(s in events.ILLNESSES[c["illness"]]["symptoms"] for s in c["symptoms"])
    p = events.make_police_case(rng, money=12.5)
    assert p["cash"] <= 12


def test_emergency_scenes_only_visible_during_event(tmp_path):
    p = Profile(tmp_path / "p.json")
    assert not CLINIC.visible(p) and not CLINIC.available(p)[0]
    p.trigger_event("police", random.Random(3))
    lost = p.data["event"]["case"]["cash"]
    assert p.data["money"] == 120 - lost and POLICE.visible(p) and not CLINIC.visible(p)
    v = p.view()
    assert "case" not in v["event"] and v["event"]["title"] and "tomorrow" not in v   # 細節不給畫面


def test_new_day_rolls_event_and_punishes_ignoring_it(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.end_day(random.Random(0), chance=1.0)
    assert p.data["event"] and p.data["news"]
    kind = p.data["event"]["kind"]
    p.end_day(random.Random(0), chance=1.0)            # 沒去處理
    assert p.data["event"] is None                      # 處理掉後當天不會再來一個
    if kind == "clinic":
        assert p.data["energy"] == 100 - events.SICK_PENALTY
    assert any("沒" in n for n in p.data["news"])


def test_tomorrow_effects(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.trigger_event("police")
    p.apply({"event_resolved": True, "tomorrow": [{"money": 45, "note": "found"}, {"energy_penalty": 30}]}, REC)
    assert p.data["event"] is None
    m = p.data["money"]
    p.end_day(chance=0)
    assert p.data["money"] == m + 45 and p.data["energy"] == 70 and p.data["news"] == ["found"] and p.data["tomorrow"] == []


# ---------- 看醫生 ----------
def test_clinic_flow_with_allergy_told():
    ctx = CLINIC.new_context()                     # 固定病例：流感、對 ibuprofen 過敏
    ctx.player_text = "I'm allergic to ibuprofen."
    assert "Rejected" in run(ctx, CLINIC, "examine")
    run(ctx, CLINIC, "record_symptom", symptom="high fever, 38.6")
    run(ctx, CLINIC, "record_symptom", symptom="my head hurts")
    assert "already" in run(ctx, CLINIC, "record_symptom", symptom="High fever, 38.6")
    assert "allergies" in run(ctx, CLINIC, "prescribe", medicine="acetaminophen")   # 沒問過敏不能開藥
    assert "Do not guess" in run(ctx, CLINIC, "record_history", item="started", value="last night")
    ctx.player_text = "It started last night. And I'm allergic to ibuprofen."
    run(ctx, CLINIC, "record_history", item="started", value="last night")
    run(ctx, CLINIC, "record_history", item="allergy", value="allergic to ibuprofen")
    assert "examine" in run(ctx, CLINIC, "prescribe", medicine="acetaminophen")
    assert "flu" in run(ctx, CLINIC, "examine")
    assert "Rejected" in run(ctx, CLINIC, "prescribe", medicine="ibuprofen")       # 病歷寫了過敏，程式擋
    assert "Instructions" in run(ctx, CLINIC, "prescribe", medicine="acetaminophen")
    assert ctx.finished and ctx.outcome == "treated"
    out = CLINIC.judge(ctx)
    assert out["completed"] == 5 and out["total_items"] == 6        # 咳嗽沒講
    d = CLINIC.profile_delta(ctx, out, None)
    assert d["money"] == -15 and d["event_resolved"] and d["relationships"] == {"Dr. Patel": 1}
    assert "Do NOT call" in run(ctx, CLINIC, "record_symptom", symptom="cough")


def test_clinic_allergy_not_told_causes_reaction():
    ctx = CLINIC.new_context()
    run(ctx, CLINIC, "record_symptom", symptom="fever")
    run(ctx, CLINIC, "record_symptom", symptom="cough")
    ctx.player_text = "When did it start?"
    assert "Do not guess" in run(ctx, CLINIC, "record_history", item="allergy", value="none")  # 病人沒講不能記
    ctx.player_text = "No, I don't have any."
    run(ctx, CLINIC, "record_history", item="allergy", value="no allergies")       # 玩家講錯
    run(ctx, CLINIC, "examine")
    run(ctx, CLINIC, "prescribe", medicine="ibuprofen")
    assert ctx.outcome == "reaction"
    out = CLINIC.judge(ctx)
    assert "過敏" in out["notes"][0]
    assert CLINIC.profile_delta(ctx, out, None)["tomorrow"][0]["energy_penalty"] == 30


def test_clinic_brief_hides_the_case():
    ctx = CLINIC.new_context()
    b = CLINIC.brief(ctx)
    assert "ibuprofen" not in b and "flu" not in b.lower() and "NOT ASKED" in b   # 醫生不能先知道
    snap = CLINIC.snapshot(ctx)
    assert snap["handout"]["button"].startswith("情境卡") and "布洛芬" in snap["handout"]["sections"][2]["text"]


def test_clinic_case_from_profile(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.trigger_event("clinic", random.Random(5))
    assert CLINIC.new_context(p).case == p.data["event"]["case"]


def test_clinic_claims():
    ctx = CLINIC.new_context()
    assert unbacked_claims(ctx, "Let me take a quick look at your throat.", CLINIC.claims) == ["examine"]
    assert unbacked_claims(ctx, "I'll prescribe some acetaminophen.", CLINIC.claims) == ["prescribe"]
    assert unbacked_claims(ctx, "When did it start?", CLINIC.claims) == []
    assert unbacked_claims(ctx, "Since you are allergic to ibuprofen, we'll use something else.",
                           CLINIC.claims) == ["record_history"]


# ---------- 報案 ----------
def test_police_matching():
    from scenes.police.scene import digits, field_ok
    case = {"location": 0, "time": 0, "color": 0, "feature": 2, "cash": 45, "phone": "555-0142"}
    assert field_ok(case, "description", "brown wallet with a cat keychain")
    assert not field_ok(case, "description", "black wallet with a cat keychain")
    assert field_ok(case, "location", "third floor of the library")
    assert field_ok(case, "time", "around 9 pm yesterday") and not field_ok(case, "time", "around 19:00")
    assert field_ok(case, "contents", "forty-five dollars and my student ID")
    assert digits("five five five, oh one four two") == "5550142"
    assert field_ok(case, "phone", "555 0142") and not field_ok(case, "phone", "555-0124")


def test_police_flow_and_chance():
    ctx = POLICE.new_context()   # 固定：咖啡色皮夾、圖書館、昨晚 9 點、$45、555-0142
    run(ctx, POLICE, "fill_report", field="description", value="black leather wallet")
    assert "Rejected" in run(ctx, POLICE, "submit_report")
    assert "Corrected" in run(ctx, POLICE, "fill_report", field="description", value="brown leather wallet")
    run(ctx, POLICE, "fill_report", field="location", value="the library")
    run(ctx, POLICE, "fill_report", field="time", value="around 9 last night")
    run(ctx, POLICE, "fill_report", field="contents", value="$45 cash and a student ID card")
    run(ctx, POLICE, "fill_report", field="phone", value="555-0124")              # 電話講錯
    snap = POLICE.snapshot(ctx)["objectives"]["items"]
    assert snap[4]["note"].startswith("⚠️") and snap[0]["done"]
    assert "case number" in run(ctx, POLICE, "submit_report").lower()
    out = POLICE.judge(ctx)
    assert out["completed"] == 4 and out["chance"] == 80 and ctx.finished
    POLICE.rng = random.Random(0)                                                  # random() = 0.84 > 0.8
    d = POLICE.profile_delta(ctx, out, None)
    assert "money" not in d["tomorrow"][0] and "relationships" not in d


def test_police_brief_hides_the_case():
    b = POLICE.brief(POLICE.new_context())
    assert "brown" not in b and "library" not in b and "555" not in b and "EMPTY" in b


# ---------- WebSocket ----------
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "profile", Profile(tmp_path / "p.json"))
    monkeypatch.setattr(server.tts, "warm", lambda *a, **k: None)
    with TestClient(server.app) as c:
        yield c


def test_ws_emergency_flow(client):
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "start", "scene": "clinic", "provider": "ollama"})
        assert ws.receive_json()["type"] == "error"                        # 沒有事件不能去
        ws.send_json({"type": "debug_event", "kind": "clinic"})
        m = ws.receive_json()
        assert m["scenes"][0]["id"] == "clinic" and m["scenes"][0]["emergency"] and m["profile"]["event"]["icon"]
        ws.send_json({"type": "start", "scene": "clinic", "provider": "ollama", "voice_on": False})
        intro, st, greet = ws.receive_json(), ws.receive_json(), ws.receive_json()
        assert intro["npc"] == "Dr. Patel" and intro["male"] is False and st["handout"]["sections"]
        ws.send_json({"type": "end"})
        ws.receive_json()
        r = ws.receive_json()
        assert r["replayable"] is False and r["notes"] and r["profile"]["event"] is None
        assert r["profile_delta"]["tomorrow"][0]["energy_penalty"] == events.SICK_PENALTY
        ws.send_json({"type": "menu"})
        assert [s["id"] for s in ws.receive_json()["scenes"]] == ["supermarket", "classroom", "midterm", "final", "cafe", "party", "groupwork", "date"]


def test_bare_tool_text_is_detected():
    from ai.npc import find_tool_text
    # 實測：qwen2.5 把工具呼叫寫成「名字 + JSON」，沒有括號
    text = 'record_symptom {"symptom": "fever"} record_symptom {"symptom": "headache"} [thinking] When did it start?'
    assert find_tool_text(text, list(CLINIC.logic())) == [("record_symptom", {"symptom": "fever"}),
                                                          ("record_symptom", {"symptom": "headache"})]
    assert find_tool_text("Please record your symptoms.", list(CLINIC.logic())) == []


def test_prescribe_claims_after_live_miss():
    ctx = CLINIC.new_context()
    said = "I will prescribe acetaminophen for your fever. Here are the instructions: take two tablets."
    assert unbacked_claims(ctx, said, CLINIC.claims) == ["prescribe"]
    ctx.medicine = "acetaminophen"                                  # 開完藥之後重複用法不算
    assert unbacked_claims(ctx, said, CLINIC.claims) == []


def test_tool_budget_per_turn():
    # 實測：模型一步平行呼叫九個工具（每種藥都試），每一步重來，直到逾時
    from scenes.base import TOOL_BUDGET
    ctx = CLINIC.new_context()
    ctx.turn_start = 0
    out = [run_tool(ctx, CLINIC, "prescribe", {"medicine": m}) for m in ["ibuprofen"] * (TOOL_BUDGET + 2)]
    assert "Too many" not in out[TOOL_BUDGET - 1] and "Too many" in out[TOOL_BUDGET]
    ctx.turn_start = len(ctx.tool_log)                              # 玩家講下一句就重新計算
    assert "Too many" not in run_tool(ctx, CLINIC, "examine", {})


def test_key_value_tool_text_is_detected():
    from ai.npc import find_tool_text
    text = '-record_history item "allergy" value "ibuprofen"\n-prescribe medicine "acetaminophen"\n\nTake care!'
    assert find_tool_text(text, list(CLINIC.logic())) == [("record_history", {"item": "allergy", "value": "ibuprofen"}),
                                                          ("prescribe", {"medicine": "acetaminophen"})]
    assert find_tool_text("I will prescribe some medicine for you.", list(CLINIC.logic())) == []
