"""每週不一樣的派對和約會（主題、近況、湖邊的季節），和每週一的生活費。全部不呼叫模型。"""
import pytest

import scenes
from engine import calendar, ending, events
from engine.profile import Profile
from scenes.date.scene import DateContext, cat_zh
from scenes.date.spots import setting
from scenes.party.scene import FACTS, TOPIC_RE, PartyContext, first_person
from scenes.party.weeks import NEWS, NEWS_RE, THEMES, news_key, news_week

PARTY, DATE = scenes.get("party"), scenes.get("date")


def at(tmp_path, day: int) -> Profile:
    p = Profile(tmp_path / "p.json")
    p.data["day"] = day
    return p


# ---------- 資料 ----------
def test_every_week_has_a_theme_and_news_for_everyone():
    assert sorted(THEMES) == list(range(1, calendar.WEEKS + 1))
    assert len({t.banner for t in THEMES.values()}) == calendar.WEEKS
    assert len({t.greeting for t in THEMES.values()}) == calendar.WEEKS
    for n in FACTS:
        assert sorted(NEWS[n]) == list(range(1, calendar.WEEKS + 1)), n
        assert len({f[0] for f in NEWS[n].values()}) == calendar.WEEKS


@pytest.mark.parametrize("name", list(NEWS))
def test_news_keywords_are_unique(name):
    """關鍵字要對得到自己那件事（照角色會說的第一人稱），又不能對到別週的近況或固定的 4 件事（約會「記得」會誤判）。"""
    for w, (fact, _, _) in NEWS[name].items():
        rx = NEWS_RE[name][w]
        assert rx.search(first_person(fact)), (name, w)
        assert not any(rx.search(f[0]) for w2, f in NEWS[name].items() if w2 != w), (name, w)
        assert not any(rx.search(f[0]) for f in FACTS[name].values()), (name, w)


@pytest.mark.parametrize("text,news", [
    ("How was your week?", True), ("How's your week going, Kofi?", True), ("What's new with you?", True),
    ("What have you been up to?", True), ("Anything new this week?", True), ("What did you do this week?", True),
    ("How was your weekend?", False), ("What are you doing this weekend?", False), ("Where are you from?", False),
])
def test_news_question(text, news):
    assert bool(TOPIC_RE["news"].search(text)) == news


def test_news_keys():
    assert news_key(3) == "news3" and news_key(0) == "news1" and news_key(14) == "news10"
    assert news_week("news7") == 7 and news_week("news11") is None and news_week("home") is None


# ---------- 派對 ----------
def test_party_theme_follows_the_week(tmp_path):
    assert PARTY.for_profile(None) is PARTY
    wk2 = PARTY.for_profile(at(tmp_path, 12))          # 第 2 週星期五
    assert wk2.week == 2 and "電影之夜" in wk2.subtitle and "popcorn" in wk2.skill.meta["greeting"]
    assert "movie night" in wk2.skill.body and "mixer" not in wk2.skill.body.split("</the_party>")[0]
    assert "<how_you_talk>" in wk2.skill.body and wk2.intro()["banner"] == "MOVIE NIGHT"
    assert PARTY.intro()["banner"] == "INTERNATIONAL MIXER"
    card = PARTY.card(at(tmp_path, 68))
    assert "期末告別派對" in card["subtitle"]


def test_party_learns_this_weeks_news(tmp_path):
    wk3 = PARTY.for_profile(at(tmp_path, 19))          # 第 3 週星期五
    ctx = wk3.new_context()
    assert ctx.week == 3
    wk3.before_turn(ctx, "Hi, I'm Amy. Kofi, how was your week?")
    assert ctx.topics == ["news3"]
    assert "peanut butter" in wk3.brief_for(ctx, "Kofi")
    wk3.after_line(ctx, "Kofi", "Haha, I tried a burger with peanut butter. It was good!")
    assert ctx.learned["Kofi"] == ["news3"]
    snap = wk3.snapshot(ctx)
    kofi = next(i for i in snap["objectives"]["items"] if "Kofi" in i["label"])
    assert kofi["done"] and kofi["note"] == "1/5"
    assert "花生醬漢堡" in next(r for r in snap["panel"]["rows"] if r["label"] == "Kofi")["value"]
    delta = wk3.profile_delta(ctx, {}, None)
    assert delta["known"] == {"Kofi": ["news3"]} and delta["relationships"] == {"Kofi": 1}


def test_news_from_different_weeks_add_up(tmp_path):
    p = at(tmp_path, 12)
    p.apply({"known": {"Sofia": ["home", "news2"]}}, {})
    p.apply({"known": {"Sofia": ["news3", "home"]}}, {})
    assert p.data["known"]["Sofia"] == ["home", "news2", "news3"]


def test_party_hint_about_news():
    ctx = PartyContext()
    PARTY.before_turn(ctx, "Where are you from, Sofia?")
    PARTY.after_line(ctx, "Sofia", "I'm from Milan!")
    assert any("How was your week" in n for n in PARTY.judge(ctx)["notes"])


# ---------- 約會 ----------
def test_date_scenery_changes_with_the_season(tmp_path):
    assert "warm" in setting(1) and "leaves" in setting(5) and "windy" in setting(7) and "snow" in setting(10)
    p = at(tmp_path, 69)                                # 第 10 週星期六
    p.data["relationships"] = {"Hana": 3}
    d = DATE.for_profile(p)
    assert "first snow" in d.skill.body and "sunny Saturday" not in d.skill.body
    ctx = d.new_context(p)
    assert ctx.week == 10 and "first snow" in d.brief(ctx) and "come back and study here again" in d.brief(ctx)


def test_date_asks_this_weeks_news():
    ctx = DateContext(partner="Sofia", week=4)
    DATE.before_turn(ctx, "So, how was your week?")
    assert ctx.topics == ["news4"]
    DATE.after_reply(ctx, "Great! My model got the best grade in my design class.")
    assert ctx.learned == ["news4"] and "第 4 週的近況" in DATE._items(ctx)[1][2]


def test_date_remembers_old_news():
    ctx = DateContext(partner="Sofia", week=6, known=["home", "news2"])
    DATE.before_turn(ctx, "Do you still take the bus to the airport by mistake?")
    assert ctx.remembered == "news2" and cat_zh("news2") == "第 2 週的近況"
    brief = DATE.brief(ctx)
    assert "(Earlier this semester) You took the wrong bus" in brief and "remembered something" in brief


# ---------- 生活費 ----------
def test_living_cost_every_monday(tmp_path):
    p = at(tmp_path, 7)                                 # 第 1 週星期日
    p.data["money"] = 100.0
    p.end_day(chance=0)                                 # → 第 2 週星期一
    assert p.data["day"] == 8 and p.data["money"] == 100 - events.LIVING_COST
    assert any("生活費" in n for n in p.data["news"])
    p.end_day(chance=0)                                 # 星期二不扣
    assert p.data["money"] == 100 - events.LIVING_COST and not any("生活費" in n for n in p.data["news"])


def test_living_cost_not_enough_money(tmp_path):
    p = at(tmp_path, 14)
    p.data["money"] = 20.0
    p.end_day(chance=0)
    assert p.data["money"] == 0
    assert p.data["energy"] == p.data["max_energy"] - events.HUNGRY_PENALTY
    assert any("泡麵" in n for n in p.data["news"])


def test_bill_in_menu(tmp_path):
    p = at(tmp_path, 10)                                # 第 2 週星期三
    p.data["money"] = 30.0
    bill = p.view()["bill"]
    assert bill == {"amount": events.LIVING_COST, "in_days": 5, "short": True}
    assert at(tmp_path, 14).view()["bill"]["in_days"] == 1


def test_saver_threshold_fits_living_costs():
    """9 次生活費以後，一週打工 3 次存不到 saver；幾乎天天打工、少花錢才拿得到。"""
    bills = events.LIVING_COST * (calendar.WEEKS - 1)
    three_a_week = 120 + 14 * 3 * calendar.WEEKS - bills
    almost_daily = 120 + 14 * 6 * calendar.WEEKS - bills
    assert ending.MONEY_GOOD <= three_a_week < ending.SAVER_AT < almost_daily
