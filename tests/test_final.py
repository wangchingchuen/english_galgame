"""期末考：共用考試框架、考試日、學期總成績。全部不呼叫模型。"""
import asyncio
import random

import scenes
from engine import calendar
from engine.profile import Profile
from scenes.exam import caps, record_turn

FINAL, MIDTERM = scenes.get("final"), scenes.get("midterm")
GOOD = ["I enjoyed learning about urban heat islands, because my hometown is very hot in summer.",
        "Cities burn a lot of coal and gas, and that releases carbon dioxide, which causes climate change. One "
        "way is to put solar panels on roofs, and another way is to save energy with LED bulbs.",
        "Green roofs are more expensive than trees, but trees give shade on the street. Overall, I think trees "
        "are better because they cool the city and they are cheaper.",
        "For example, we could plant trees next to bus stops."]


def answered(lines):
    ctx = FINAL.new_context()
    for line in lines:
        record_turn(ctx, line)
    return ctx


def test_final_uses_its_own_questions_and_keywords():
    ctx = answered(GOOD)
    assert ctx.finished and [caps(ctx, i)[0] for i in range(4)] == [4, 4, 4, 4]
    one = answered([GOOD[0], "We burn a lot of coal, and it makes CO2."])
    assert caps(one, 1)[0] == 2                                   # 少了「辦法」那一組
    assert "Compare two solutions" in FINAL.scripted_reply(answered(GOOD[:2])).line


def test_final_day_and_course_grade(tmp_path):
    p = Profile(tmp_path / "p.json")
    assert p.data["final_day"] == calendar.FINAL_DAY and not FINAL.available(p)[0]
    p.data["day"] = p.data["final_day"]
    p.data["grades"]["ENV 101"] = [67]
    p.data["exams"]["ENV 101"] = 80
    ctx = FINAL.new_context(p)
    assert FINAL.available(p)[0] and ctx.midterm == 80
    for line in GOOD:
        record_turn(ctx, line)
    out = FINAL.judge(ctx)
    assert "× 30%" in out["notes"][-1] and out["summary_line"].startswith("期末考")
    p.apply(FINAL.profile_delta(ctx, out, None), {"scene": "final", "title": "x", "completed": 4, "total": 4})
    r = p.view()["report"]["ENV 101"]
    assert r["final"] == out["grade"] and r["total"] == round(67 * .3 + 80 * .3 + out["grade"] * .4)
    assert not FINAL.visible(p) and p.view()["exam"] is None


def test_menu_countdown_moves_to_the_final(tmp_path):
    p = Profile(tmp_path / "p.json")
    assert p.view()["exam"]["kind"] == "midterm"
    p.data["exams"]["ENV 101"] = 70
    ex = p.view()["exam"]
    assert ex["kind"] == "final" and ex["name"] == "期末口說考" and ex["in_days"] == calendar.FINAL_DAY - 1


def test_missing_the_final_gives_zero(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.data["day"] = p.data["final_day"]
    p.end_day(random.Random(0), chance=0)
    assert p.data["finals"]["ENV 101"] == 0 and any("期末口說考" in n for n in p.data["news"])


def test_old_save_gets_final_after_midterm(tmp_path):
    f = tmp_path / "p.json"
    f.write_text('{"day": 64, "exam_day": 66}', encoding="utf-8")
    assert Profile(f).data["final_day"] == 73
    f.write_text('{"day": 9, "exam_day": 5, "final_day": 12, "exams": {"ENV 101": 80}}', encoding="utf-8")
    p = Profile(f).data                                       # 兩週學期的舊存檔：考過的期中不動，期末改到第 10 週
    assert p["exam_day"] == 5 and p["final_day"] == calendar.FINAL_DAY
