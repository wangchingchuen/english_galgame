"""學期：課表、最後一天的結局、告別信（不呼叫模型）。"""
import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import scenes
from ai import llm
from engine import calendar, ending
from engine.profile import Profile


def fresh(tmp_path, **kw) -> Profile:
    p = Profile(tmp_path / "p.json")
    p.data.update(kw)
    return p


# ---------- 課表 ----------
def test_schedule_and_timetable(tmp_path):
    assert calendar.on_schedule("classroom", 1) and not calendar.on_schedule("classroom", 2)   # 一 ✓、二 ✗
    assert calendar.on_schedule("groupwork", 2) and calendar.on_schedule("date", 7)
    assert calendar.on_schedule("supermarket", 7) and not calendar.on_schedule("cafe", 7)       # 打工週日休息
    assert calendar.days_label("party") == "五、六" and calendar.days_label("supermarket") == ""
    p = fresh(tmp_path, day=65)                                                                 # 第 10 週星期二
    t = p.view()["timetable"]
    assert [d["day"] for d in t] == list(range(64, 71)) and t[1]["today"] and t[0]["past"]
    assert t[4]["exam"] == "期末口說考" and t[6]["last"] and "date" in t[6]["scenes"]
    assert p.view()["days_left"] == 5 and calendar.SEMESTER_DAYS == 70
    assert fresh(tmp_path, day=30).view()["timetable"][4]["exam"] == "期中口說考"              # 第 5 週星期五


def test_scene_locked_off_schedule(tmp_path):
    p = fresh(tmp_path, day=2)
    card = scenes.get("classroom").card(p)
    assert not card["available"] and card["reason"] == "課表：今天星期二沒有" and card["days"] == "一、三"
    assert scenes.get("groupwork").available(p) == (True, "")


def test_schedule_can_be_turned_off(tmp_path, monkeypatch):
    monkeypatch.setattr(calendar, "SCHEDULE_ON", False)
    assert scenes.get("classroom").available(fresh(tmp_path, day=2)) == (True, "")


# ---------- 結局 ----------
def test_last_day_ends_the_semester(tmp_path):
    p = fresh(tmp_path, day=calendar.SEMESTER_DAYS, grades={"ENV 101": [90]}, exams={"ENV 101": 85},
              finals={"ENV 101": 88}, english={"fluency": 170, "politeness": 180, "accuracy": 160},
              relationships={"Hana": 30, "Kofi": 26, "Sofia": 22}, romance={"partner": "Hana", "day": 60}, money=420)
    p.end_day(chance=0)
    e = p.data["ending"]
    assert p.data["day"] == calendar.SEMESTER_DAYS and e["id"] == "perfect" and e["writer"] == "Hana"
    assert [d["good"] for d in e["dims"]] == [True, True, True, True, True]
    p.end_day(chance=0)                                                        # 結束後不會再往下一天
    assert p.data["day"] == calendar.SEMESTER_DAYS
    ok, why = scenes.get("supermarket").available(p)
    assert not ok and why == "學期結束了"
    p.reset()
    assert p.data["ending"] is None and p.data["day"] == 1


@pytest.mark.parametrize("data, expect", [
    ({"romance": {"partner": "Kofi"}, "finals": {"ENV 101": 0}}, "romance"),
    ({"finals": {"ENV 101": 0}, "exams": {"ENV 101": 0}, "relationships": {"Sofia": 5, "Kofi": 5}}, "struggle"),
    ({"grades": {"ENV 101": [95]}, "exams": {"ENV 101": 90}, "finals": {"ENV 101": 92},
      "english": {"fluency": 80, "politeness": 60, "accuracy": 20}}, "scholar"),
    ({"grades": {"ENV 101": [70]}, "exams": {"ENV 101": 70}, "finals": {"ENV 101": 70},
      "relationships": {"Sofia": 20, "Hana": 25, "Kofi": 19}}, "popular"),
    ({"grades": {"ENV 101": [70]}, "exams": {"ENV 101": 70}, "finals": {"ENV 101": 70}, "money": 520}, "saver"),
    ({"grades": {"ENV 101": [70]}, "exams": {"ENV 101": 70}, "finals": {"ENV 101": 70}, "money": 150,
      "relationships": {"Sofia": 8, "Hana": 9}}, "ordinary"),   # 舊的門檻（8）在每週上限 3 之後不夠
    ({"grades": {"ENV 101": [70]}, "exams": {"ENV 101": 70}, "finals": {"ENV 101": 70}, "money": 20}, "ordinary"),
])
def test_ending_choice(tmp_path, data, expect):
    p = fresh(tmp_path, day=calendar.SEMESTER_DAYS, **data)
    assert ending.compute(p.data)["id"] == expect


def test_writer():
    assert ending.closest({"relationships": {}}) is None
    assert ending.closest({"relationships": {"Sofia": 2, "Kofi": 4}}) == "Kofi"
    assert ending.closest({"relationships": {"Kofi": 9}, "romance": {"partner": "Sofia"}}) == "Sofia"


# ---------- 告別信 ----------
def test_to_you():
    assert ending.to_you("The student is from Taichung.") == "you are from Taichung"
    assert ending.to_you("The student loves bubble tea.") == "you love bubble tea"
    assert ending.to_you("The student studies environmental engineering.") == "you study environmental engineering"
    assert ending.to_you("The student went to the night market with their roommate.") == \
        "you went to the night market with your roommate"
    assert ending.to_you("The student's brother lives in Tainan.") == "your brother lives in Tainan"


def test_letter_validation_and_fallback():
    mem = ["The student loves bubble tea."]
    good = "Dear Amy, this semester was so fun. I will miss drinking bubble tea with you after class. Visit me! Sofia"
    assert ending.valid_letter(good, "Amy", mem)
    assert not ending.valid_letter("Dear Amy, I will miss our trip to Paris and the concert we went to. Love, Sofia", "Amy", mem)
    assert not ending.valid_letter("親愛的 Amy，這學期很開心，我們一起喝珍奶，很想念你。", "Amy", mem)
    # 實測：qwen 把玩家「跟室友去夜市」寫成「我們一起逛夜市」、編出「我們的讀書會」
    assert not ending.valid_letter("Dear Amy, it feels like only yesterday we were exploring the night market and "
                                   "drinking bubble tea. I will miss you. Sofia", "Amy", mem)
    assert not ending.valid_letter("Dear Amy, I'll miss our study sessions. I remember you told me you love bubble tea. "
                                   "Take care, Kofi", "Amy", mem)
    lake = "Dear Amy, I remember you told me you love bubble tea. Our walks by the lake were my favorite. Love, Sofia"
    assert ending.valid_letter(lake, "Amy", mem, couple=True) and not ending.valid_letter(lake, "Amy", mem)
    letter = ending.fallback_letter("Sofia", "Amy", mem, partner=True)
    assert letter.startswith("Dear Amy,") and "you love bubble tea" in letter and letter.endswith("Love,\nSofia")


def run_letter(claude, text):
    claude.handler = lambda kw: text
    data = {"player_name": "Amy", "memories": {"Hana": ["The student is from Taichung."]}, "romance": None}
    return asyncio.run(ending.write_letter(data, {"writer": "Hana"}))


def test_write_letter_agent_or_fallback(claude):
    ok = run_letter(claude, "Dear Amy, thank you for this semester. I hope I can visit Taichung one day "
                                 "and see your home. Hana")
    assert ok["by"] == "agent" and ok["writer"] == "Hana"
    assert claude.calls[0]["model"] == llm.OPUS
    bad = run_letter(claude, "Dear Amy, remember our trip to the mountains? Hana")
    assert bad["by"] == "fallback" and "you are from Taichung" in bad["text"]
    retry = claude.calls[-1]["messages"]                                  # 重寫：接在同一段對話後面
    assert len(retry) == 3 and retry[-1]["content"].startswith("Write the letter again.")


def test_ws_last_day_shows_ending(tmp_path, monkeypatch):
    import server
    p = fresh(tmp_path, day=calendar.SEMESTER_DAYS, relationships={"Kofi": 2})
    monkeypatch.setattr(server, "profile", p)

    async def letter(data, end, **kw):
        return {"writer": end["writer"], "text": "Dear friend, ...", "by": "fallback"}

    monkeypatch.setattr(server.ending, "write_letter", letter)
    with TestClient(server.app).websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "end_day"})
        assert ws.receive_json() == {"type": "evaluating", "what": "letter"}
        m = ws.receive_json()
        assert m["type"] == "menu" and m["profile"]["ending"]["letter"]["writer"] == "Kofi"
        assert not any(s["available"] for s in m["scenes"])
