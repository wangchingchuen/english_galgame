"""學期模擬之後調的平衡：關係每週上限、英文範圍、突發事件不連續一樣、約會的「聊到夢想或心事」。不呼叫模型。"""
import random

import scenes
from engine import ending, events
from engine.profile import REL_WEEK_CAP, STAT_RANGE, Profile
from scenes.date.scene import DateContext

DATE = scenes.get("date")


def at(tmp_path, day=3):
    p = Profile(tmp_path / "p.json")
    p.data["day"] = day
    return p


def test_relationship_weekly_cap(tmp_path):
    p = at(tmp_path, day=3)
    out = p.apply({"relationships": {"Sofia": 2, "Kofi": 1}}, {"scene": "party"})
    assert out["relationships"] == {"Sofia": 2, "Kofi": 1}
    out = p.apply({"relationships": {"Sofia": 2, "Kofi": 1}}, {"scene": "date"})
    assert out["relationships"] == {"Sofia": REL_WEEK_CAP - 2, "Kofi": 1}
    p.apply({"relationships": {"Sofia": -1}}, {"scene": "x"})                  # 扣分不受上限影響
    assert p.data["relationships"] == {"Sofia": 2, "Kofi": 2}
    p.data["day"] = 8                                                          # 下一週重新算
    p.apply({"relationships": {"Sofia": 2}}, {"scene": "party"})
    assert p.data["relationships"]["Sofia"] == 4


def test_english_range_is_wide_enough_for_a_semester(tmp_path):
    p = at(tmp_path)
    for _ in range(40):
        p.apply({"english": {"fluency": 2}}, {"scene": "x"})
    assert p.data["english"]["fluency"] == 80 < STAT_RANGE[1]
    assert ending.english_level(620)[0].startswith("流利") and ending.english_level(130)[0].startswith("進步")
    assert ending.english_level(60)[0].startswith("還在努力")


def test_events_do_not_repeat_back_to_back():
    data = {"money": 100, "max_energy": 100, "energy": 100, "tomorrow": [], "event": None, "day": 2}
    rng, kinds = random.Random(5), []
    for _ in range(30):
        events.new_day(data, rng, chance=1.0)
        kinds.append(data["event"]["kind"])
        data["event"] = None                                                   # 當作處理好了
    assert all(a != b for a, b in zip(kinds, kinds[1:])) and len(set(kinds)) == 4


def test_date_deep_talk_counts_after_facts_are_known():
    """學期模擬：夢想和心事都知道之後，「聊到夢想或心事」原本永遠做不到。"""
    ctx = DateContext(partner="Sofia", known=["home", "dream", "feelings"])
    DATE.before_turn(ctx, "What's your dream for the future?")
    assert ctx.topics == ["dream"]
    DATE.after_reply(ctx, "I still want to design a big library in Milan one day!")
    assert ctx.deep and not ctx.learned and "米蘭" in DATE._items(ctx)[4][2]


# ---------- 結局配分 ----------
def semester_data(**kw):
    d = {"day": 70, "money": 0.0, "english": {}, "relationships": {}, "grades": {"ENV 101": [90]},
         "class_weeks": {"1": 90}, "exams": {"ENV 101": 90}, "finals": {"ENV 101": 90}}
    d.update(kw)
    return d


def test_weights_add_up_and_ratio_is_clamped():
    assert sum(ending.WEIGHTS.values()) == 100
    assert ending.ratio("money", -50) == 0 and ending.ratio("money", 300) == 0.5 and ending.ratio("money", 900) == 1


def test_total_score_is_weighted_ratios():
    e = ending.compute(semester_data(english={"fluency": 100, "politeness": 100, "accuracy": 100},
                                     relationships={"Sofia": 15, "Kofi": 15, "Hana": 15}, money=300.0))
    # 學業 90% × 30 + 英文 50% × 25 + 朋友 50% × 20 + 戀愛 0 + 存款 50% × 15 = 27 + 12.5 + 10 + 7.5
    assert e["total"] == 57 and e["id"] == "scholar"                       # 學業 (90+50)/2 = 70% 最突出
    dims = {d["key"]: d for d in e["dims"]}
    assert dims["grade"]["score"] == 90 and dims["money"]["score"] == 50 and dims["romance"]["weight"] == 10
    assert e["summary"].startswith("學期總分 57 / 100。最突出的是學業（90%）")


def test_standout_dimension_picks_the_ending():
    friends = semester_data(relationships={"Sofia": 30, "Kofi": 28, "Hana": 29}, money=100.0)
    assert ending.compute(friends)["id"] == "popular"                      # 朋友 97% > 學業 45%
    saver = semester_data(money=560.0, grades={"ENV 101": [70]}, class_weeks={"1": 70},
                          exams={"ENV 101": 70}, finals={"ENV 101": 70})
    assert ending.compute(saver)["id"] == "saver"                          # 存款 93% > 學業 35%
    dull = semester_data(money=50.0, grades={"ENV 101": [70]}, class_weeks={"1": 70},
                         exams={"ENV 101": 70}, finals={"ENV 101": 70})
    assert ending.compute(dull)["id"] == "ordinary"                        # 最突出的也不到 50%


def test_romance_and_perfect():
    base = dict(romance={"partner": "Hana", "day": 60})
    assert ending.compute(semester_data(**base))["id"] == "romance"
    strong = semester_data(english={"fluency": 180, "politeness": 180, "accuracy": 180},
                           relationships={"Sofia": 30, "Kofi": 30, "Hana": 30}, money=450.0, **base)
    e = ending.compute(strong)
    assert e["total"] >= ending.PERFECT_AT and e["id"] == "perfect"
    failed = semester_data(grades={"ENV 101": [0]}, class_weeks={"1": 0}, exams={"ENV 101": 0},
                           finals={"ENV 101": 0}, **base)
    assert ending.compute(failed)["id"] == "romance"                       # 被當了，但遇見了一個人


def test_no_scholar_with_a_low_grade():
    d = semester_data(english={"fluency": 150, "politeness": 150, "accuracy": 150}, money=100.0,
                      grades={"ENV 101": [65]}, class_weeks={"1": 65}, exams={"ENV 101": 65}, finals={"ENV 101": 65})
    assert ending.compute(d)["id"] == "ordinary"          # 學業 (65+75)/2 = 70% 最高，但成績 D 不算學霸
