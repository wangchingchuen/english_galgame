"""期中考與行事曆：流程由程式控管、分數上限、評分 Agent 失敗時的備案、成績單。全部不呼叫模型。"""
import asyncio
import random

import pytest
from fastapi.testclient import TestClient

import scenes
import server
from engine import calendar
from engine.profile import Profile
from scenes.midterm.scene import ExamScore, PartScore, caps, classify, merge, record_turn

EXAM = scenes.get("midterm")
GOOD = ["My name is Amy. I'm from Taichung, Taiwan, and I study environmental engineering here.",
        "One reason is that dark asphalt roads absorb sunlight. Another reason is that there are fewer trees.",
        "I think planting trees would work best in Taichung, because trees give shade and the streets get cooler.",
        "For example, we could plant trees along the main roads near the night markets."]


def answered(lines):
    ctx = EXAM.new_context()
    for line in lines:
        record_turn(ctx, line)
    return ctx


# ---------- 行事曆 ----------
def test_calendar_labels_and_report():
    assert calendar.date_label(1) == "第 1 週 星期一" and calendar.date_label(9) == "第 2 週 星期二"
    data = {"grades": {"ENV 101": [33, 67]}, "exams": {"ENV 101": 80}}
    assert calendar.report(data)["ENV 101"] == {"class": 67, "midterm": 80, "final": None, "total": 75, "letter": "C"}
    assert calendar.report({"grades": {"ENV 101": [67]}, "exams": {}})["ENV 101"]["total"] is None


def test_exam_only_on_exam_day_and_once(tmp_path):
    p = Profile(tmp_path / "p.json")
    ok, reason = EXAM.available(p)
    assert EXAM.visible(p) and not ok and "還有 4 天" in reason
    p.data["day"] = p.data["exam_day"]
    assert EXAM.available(p)[0]
    p.apply({"exam": {"ENV 101": 72}}, {"scene": "midterm", "title": "x", "completed": 4, "total": 4})
    assert not EXAM.visible(p) and p.view()["report"]["ENV 101"]["midterm"] == 72
    assert not EXAM.replayable


def test_missing_the_exam_gives_zero(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.data["day"] = p.data["exam_day"]
    p.end_day(random.Random(0), chance=0)
    assert p.data["exams"]["ENV 101"] == 0 and any("錯過" in n for n in p.data["news"])
    assert not EXAM.visible(p)


def test_old_save_gets_exam_in_the_future(tmp_path):
    f = tmp_path / "p.json"
    f.write_text('{"day": 9}', encoding="utf-8")
    assert Profile(f).data["exam_day"] == 11


# ---------- 流程 ----------
def test_classify_turns():
    assert classify("Good afternoon, Professor Novak.") == "small_talk"
    assert classify("I'm ready.") == "small_talk"
    assert classify("Sorry, could you repeat the question, please?") == "clarify"
    assert classify("Trees.") == "answer" and classify("Yes.", current=3) == "answer"
    assert classify("I am from Taiwan and I'm ready to start my exchange year.") == "answer"


def test_engine_runs_the_exam():
    ctx = EXAM.new_context()
    assert "already asked" in EXAM.brief(ctx)
    record_turn(ctx, "Hello.")
    assert ctx.current == 0 and "only greeted" in EXAM.brief(ctx)
    record_turn(ctx, "我是台灣人")                          # 中文不算作答（language guardrail 會回覆）
    assert ctx.current == 0 and EXAM.scripted_reply(ctx) is None
    record_turn(ctx, GOOD[0])
    assert ctx.current == 1 and "two reasons" in EXAM.brief(ctx) and "no feedback" in EXAM.brief(ctx)
    record_turn(ctx, "Pardon? Can you say that again?")
    assert ctx.current == 1 and ctx.clarify == 1 and "simpler words" in EXAM.brief(ctx)
    record_turn(ctx, GOOD[1])
    record_turn(ctx, GOOD[2])
    b = EXAM.brief(ctx)
    assert ctx.current == 3 and "follow-up" in b and "planting trees" in b   # 追問要看到學生的答案
    record_turn(ctx, GOOD[3])
    assert ctx.finished and "Do NOT comment" in EXAM.brief(ctx)


def test_examiner_never_sees_the_rubric():
    ctx = answered(GOOD[:2])
    b = EXAM.brief(ctx)
    assert "Rubric" not in b and "asphalt" not in b and "points" not in b.lower()


# ---------- 分數 ----------
def test_caps_from_keywords_and_length():
    ctx = answered(GOOD)
    assert caps(ctx, 1) == (4, 3, 2)
    weak = answered(["I am Taiwan. Student.", "Hot because city.", "Tree.", "Yes."])
    assert caps(weak, 1)[0] == 1 and caps(weak, 2) == (1, 0, 1) and caps(weak, 3) == (1, 0, 0)
    one = answered([GOOD[0], "Cities are hotter because the dark roads absorb a lot of sunlight in summer."])
    assert caps(one, 1)[0] == 2                                  # 只講一個原因


def test_grader_is_capped_and_gaps_filled():
    weak = answered(["I am Taiwan. Student.", "Hot because city.", "Tree.", "Yes."])
    s = ExamScore(parts=[PartScore(part=i, content=4, language=3, reason="很好", model_answer_en="x") for i in (1, 2, 3)],
                  fluency=2, accuracy=2, vocab=[], summary="")
    parts = merge(weak, s)
    assert parts[1]["content"] == 1 and parts[1]["capped"]          # 太寬鬆 → 壓回上限
    assert parts[3]["reason"].startswith("評分 Agent 漏了")          # 少了第 4 段 → 程式評分
    # 實測：段號從 0 開始編 → 照順序對應，不是全部當成沒回應
    z = ExamScore(parts=[PartScore(part=i, content=2, language=2, reason=f"r{i}", model_answer_en="x")
                         for i in range(4)], fluency=0, accuracy=0, vocab=[], summary="")
    assert [p["reason"] for p in merge(answered(GOOD), z)] == ["r0", "r1", "r2", "r3"]


def test_grader_failure_falls_back_to_program():
    class Broken:
        def build(self):
            raise TimeoutError("cpu")
    good, weak = answered(GOOD), answered(["I am Taiwan. Student.", "Hot because city.", "Tree.", "Yes."])
    assert asyncio.run(EXAM.grade_with(Broken(), good, [])) is None and good.grader == "program"
    asyncio.run(EXAM.grade_with(Broken(), weak, []))
    g, w = EXAM.judge(good), EXAM.judge(weak)
    assert g["grade"] >= 60 and w["grade"] <= 25 and "⚠️" in g["notes"][0]
    assert EXAM.profile_delta(good, g, None)["exam"] == {"ENV 101": g["grade"]}


def test_hint_card_only_after_class(tmp_path):
    p = Profile(tmp_path / "p.json")
    assert EXAM.snapshot(EXAM.new_context(p))["handout"] is None
    p.data["grades"]["ENV 101"] = [67]
    ctx = EXAM.new_context(p)
    assert ctx.class_best == 67 and EXAM.snapshot(ctx)["handout"]["button"].startswith("提示卡")
    assert "67 × 40%" in EXAM.judge(ctx)["notes"][-1]


# ---------- WebSocket ----------
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "profile", Profile(tmp_path / "p.json"))
    monkeypatch.setattr(server.tts, "warm", lambda *a, **k: None)
    with TestClient(server.app) as c:
        yield c


def test_ws_exam_day(client):
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "menu"})
        m = ws.receive_json()
        card = next(s for s in m["scenes"] if s["id"] == "midterm")
        assert not card["available"] and m["profile"]["exam"]["in_days"] == 4 and m["profile"]["date"]
        server.profile.data["day"] = server.profile.data["exam_day"]
        ws.send_json({"type": "start", "scene": "midterm", "provider": "ollama", "voice_on": False})
        intro, st, greet = ws.receive_json(), ws.receive_json(), ws.receive_json()
        assert intro["npc"] == "Professor Novak" and "introduce yourself" in greet["line"]
        ws.send_json({"type": "end"})
        ws.receive_json()
        r = ws.receive_json()
        assert r["replayable"] is False and r["grade"] == 0 and r["profile"]["exams"] == {"ENV 101": 0}
        ws.send_json({"type": "menu"})
        assert "midterm" not in [s["id"] for s in ws.receive_json()["scenes"]]


def test_closing_line_comes_from_the_engine():
    # 實測：狀態寫了「考完了」，考官還是又追問一題 → 考完的那一句由程式說，不呼叫模型
    from ai.session import Scene
    s = Scene("ollama", "midterm")
    for line in GOOD[:3]:
        record_turn(s.ctx, line)

    from agents.models.interface import Model

    class Boom(Model):
        async def get_response(self, *a, **k):
            raise AssertionError("model was called")

        async def stream_response(self, *a, **k):
            raise AssertionError("model was called")
            yield
    s.agent = s.agent.clone(model=Boom())

    async def go():
        return [ev async for ev in s.turn(GOOD[3])]
    events = asyncio.run(go())
    assert [e["line"] for e in events if e["type"] == "clerk"] == [EXAM.closing_line()]
    assert events[-1] == {"type": "scene_over"} and s.ctx.finished


def test_overall_follows_exam_score_and_drops_chinese():
    # 實測：9 分的考卷，評分 Agent 給流暢度 +1；單字回一整句中文；範例句寫中文
    from scenes.midterm.scene import overall
    weak = answered(["I am Taiwan. Student.", "Hot because city.", "Tree.", "Yes."])
    s = ExamScore(parts=[PartScore(part=i, content=0, language=0, reason="", model_answer_en="我來自台灣")
                         for i in (1, 2, 3, 4)], fluency=1, accuracy=1,
                  vocab=["學生的回答需要更多具體資訊。", "urban heat island", "shade"], summary="")
    weak.parts = merge(weak, s)
    o = overall(weak, s)
    assert o["fluency"] == -1 and o["accuracy"] == -1
    assert o["vocab"] == ["urban heat island", "shade"]
    assert o["tips"][0].startswith("Part 1 可以這樣說：「I'm from") and "我來自" not in "".join(o["tips"])
    s.vocab = ["學生需要更多資訊"]
    assert overall(weak, s)["vocab"][:2] == ["absorb", "vegetation"]          # 單字沒給 → 講義關鍵字


def test_fixed_questions_are_read_by_the_engine():
    # 實測：考官沒照狀態換段，又問了一次第 2 段 → 固定題目由程式念；追問和重講才交給模型
    ctx = EXAM.new_context()
    record_turn(ctx, "Hello.")
    assert EXAM.scripted_reply(ctx) is None                        # 打招呼：交給模型
    record_turn(ctx, GOOD[0])
    r = EXAM.scripted_reply(ctx)
    assert r.line.startswith("Thank you. Now, part 2.") and "two reasons" in r.line
    record_turn(ctx, "Could you repeat the question, please?")
    assert EXAM.scripted_reply(ctx) is None                        # 用簡單的話重講：交給模型
    record_turn(ctx, GOOD[1])
    assert "part 3" in EXAM.scripted_reply(ctx).line
    record_turn(ctx, GOOD[2])
    assert EXAM.scripted_reply(ctx) is None                        # 追問要依答案臨場問：交給模型
