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
