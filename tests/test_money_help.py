"""錢不夠的時候：學生事務處緊急借款、打工加班；還有每週換的約會地點。全部不呼叫模型。"""
import pytest

import scenes
from engine import calendar, ending, events
from engine.profile import Profile
from scenes.date.scene import DateContext
from scenes.date.spots import ROTATION, SPOTS, bought, invite, setting, spot_for_week
from scenes.loan.scene import MAX_LOAN, REPAY, SHOW_BELOW, LoanContext, amount

LOAN, CAFE, DATE = scenes.get("loan"), scenes.get("cafe"), scenes.get("date")


def at(tmp_path, day: int = 3, money: float = 100.0) -> Profile:
    p = Profile(tmp_path / "p.json")
    p.data["day"], p.data["money"] = day, money
    return p


def say(ctx, *lines):
    for t in lines:
        LOAN.before_turn(ctx, t)
    return ctx


# ---------- 借款：聽懂玩家的話 ----------
@pytest.mark.parametrize("text,n", [
    ("Could I borrow $40?", 40), ("I need 30 dollars.", 30), ("Forty-five, please.", 45),
    ("Can I borrow forty-five dollars?", 45), ("I need about fifty.", 50), ("Maybe 25?", 25),
    ("Could I borrow one hundred dollars?", 100), ("I live in room 315.", None), ("Thank you!", None),
])
def test_amount(text, n):
    assert amount(text) == n


def test_loan_flow_needs_reason_amount_plan_then_confirm():
    ctx = say(LoanContext(money=12.5), "Hi, I'd like to ask about an emergency loan.")
    assert ctx.asked and not ctx.terms_told and "what the money is for" in LOAN.brief(ctx)
    say(ctx, "I don't have enough money for food this week.")
    assert ctx.reason and "how much" in LOAN.brief(ctx)
    say(ctx, "Could I borrow one hundred dollars?")
    assert ctx.too_much == 100 and not ctx.amount and f"at most ${MAX_LOAN}" in LOAN.brief(ctx)
    say(ctx, "Okay, then forty dollars, please.")
    assert ctx.amount == 40 and "pay it back" in LOAN.brief(ctx) and not ctx.terms_told
    say(ctx, "I work at the café, so I can pay it back every week.")
    assert ctx.terms_told and ctx.script == "terms"
    line = LOAN.scripted_reply(ctx).line
    assert "$40" in line and f"${REPAY}" in line and "3 weeks" in line
    say(ctx, "Yes, that works for me. Thank you so much!")
    assert ctx.approved and ctx.finished and "approved" in LOAN.scripted_reply(ctx).line
    out = LOAN.judge(ctx)
    assert out["completed"] == out["total_items"] == 6 and out["loan"] == 40
    delta = LOAN.profile_delta(ctx, out, None)
    assert delta["money"] == 40 and delta["loan"] == {"owed": 40, "amount": 40}


def test_loan_change_amount_after_terms_and_decline():
    ctx = say(LoanContext(), "I need to borrow money for rent. Fifty dollars. I can pay it back with my job.")
    assert ctx.terms_told and ctx.amount == 50
    say(ctx, "No, that's too much every week.")
    assert ctx.declined and not ctx.approved and "smaller" in LOAN.brief(ctx)
    say(ctx, "Can I borrow $30 instead?")
    assert ctx.amount == 30 and ctx.terms_told and ctx.script == "terms"   # 重新說明
    say(ctx, "Okay.")
    assert ctx.approved


def test_confirming_by_repeating_the_terms():
    """模擬玩家實測：確認時複述「$15 every Monday」，不能被當成改借 $15。"""
    assert amount("I will pay $15 every Monday.") is None and amount("fifteen dollars a week is fine") is None
    ctx = say(LoanContext(), "I need an emergency loan for food. Could I borrow forty dollars?",
              "I work at the café, so I can pay it back.")
    assert ctx.terms_told and ctx.amount == 40
    say(ctx, "Yes, that works for me. I understand I will pay $15 every Monday. Thank you!")
    assert ctx.approved and ctx.amount == 40


def test_pay_back_plan_numbers_are_not_the_amount():
    """模擬玩家實測（高級）：還款計畫裡的數字不能改掉借款金額。"""
    ctx = say(LoanContext(), "I need an emergency loan for food. Could I borrow forty dollars?",
              "I work at the café. I could pay it back in two installments of twenty dollars, starting this Saturday.")
    assert ctx.amount == 40 and ctx.terms_told
    say(ctx, "Yes, that works. So I'll pay $15 on the first Monday and the rest later, right? Thank you!")
    assert ctx.approved and ctx.amount == 40


def test_loan_leave_without_money():
    ctx = say(LoanContext(), "Money.", "Borrow. Fifty.", "Okay bye.")
    assert ctx.left and not ctx.approved and ctx.script == "bye"
    out = LOAN.judge(ctx)
    assert out["loan"] == 0 and "還缺" in out["notes"][0]
    assert "money" not in LOAN.profile_delta(ctx, out, None)


# ---------- 借款：選單、還款、結局 ----------
def test_loan_only_when_short(tmp_path):
    assert not LOAN.visible(at(tmp_path, money=SHOW_BELOW + 5))
    p = at(tmp_path, money=12.0)
    assert LOAN.visible(p) and LOAN.available(p) == (True, "")
    p.apply({"money": 40, "loan": {"owed": 40, "amount": 40}}, {"scene": "loan"})
    assert p.data["loan"] == {"owed": 40, "amount": 40, "day": 3}
    ok, why = LOAN.available(p)
    assert LOAN.visible(p) and not ok and "還欠 $40" in why
    assert "還欠 $40" in LOAN.card(p)["subtitle"]


def test_repay_every_monday_until_paid(tmp_path):
    p = at(tmp_path, day=7, money=200.0)
    p.data["loan"] = {"owed": 40, "amount": 40, "day": 3}
    for expect_owed in (25, 10):
        p.end_day(chance=0)                                  # 星期一
        assert p.data["loan"]["owed"] == expect_owed
        for _ in range(6):
            p.end_day(chance=0)
    p.end_day(chance=0)
    assert p.data["loan"] is None and any("還清" in n for n in p.data["news"])
    assert p.data["money"] == 200 - 3 * events.LIVING_COST - 40


def test_repay_when_broke(tmp_path):
    p = at(tmp_path, day=14, money=40.0)                      # 生活費扣完剩 $5
    p.data["loan"] = {"owed": 30, "amount": 30, "day": 9}
    p.end_day(chance=0)
    assert p.data["money"] == 0 and p.data["loan"]["owed"] == 25
    p.data["day"], p.data["money"] = 21, 0.0
    p.end_day(chance=0)
    assert any("沒錢還" in n for n in p.data["news"]) and any("加班" in n for n in p.data["news"])


def test_ending_savings_subtract_loan():
    data = {"day": 70, "money": 320.0, "loan": {"owed": 30, "amount": 30}, "relationships": {}, "english": {}}
    out = ending.compute(data)
    cash = next(d for d in out["dims"] if "存款" in d["label"])
    assert cash["value"] == "$290.00（還欠 $30）" and out["id"] != "saver"


# ---------- 打工加班 ----------
def test_extra_shift_only_when_money_is_low(tmp_path):
    p = at(tmp_path, day=3, money=30.0)
    p.apply({"money": 14}, {"scene": "cafe"})
    assert CAFE.available(p) == (True, "") and "加班" in CAFE.card(p)["subtitle"]
    p.apply({"money": 14}, {"scene": "cafe"})
    ok, why = CAFE.available(p)
    assert not ok and "加班" not in why                       # 一天最多兩班
    (tmp_path / "rich").mkdir()
    rich = at(tmp_path / "rich", day=3, money=80.0)
    rich.apply({"money": 14}, {"scene": "cafe"})
    ok, why = CAFE.available(rich)
    assert not ok and "才能加班" in why


# ---------- 約會地點 ----------
def test_spot_rotation_and_season():
    assert sorted(ROTATION) == list(range(1, calendar.WEEKS + 1)) and set(ROTATION.values()) == set(SPOTS)
    assert spot_for_week(1).id == spot_for_week(10).id == "lake"
    assert "ice cream" in invite(1) and "hot chocolate" in invite(10) and bought(10) == "兩份熱可可"
    assert "snow" in setting(10) and "aquarium" in setting(4) and "market" in setting(2)


def test_date_follows_the_spot(tmp_path):
    p = at(tmp_path, day=27, money=12.0)                      # 第 4 週星期六：水族館 $15
    p.data["relationships"] = {"Hana": 3}
    d = DATE.for_profile(p)
    assert d.title == "Saturday · Bay Aquarium" and "去水族館" in d.subtitle
    assert "aquarium" in d.skill.meta["greeting"] and "huge blue tank" in d.skill.body
    assert d.intro()["spot"] == "aquarium"
    ok, why = d.available(p)
    assert not ok and "$15" in why and "門票" in why
    p.data["money"] = 50.0
    assert d.available(p)[0]
    ctx = d.new_context(p)
    assert d.profile_delta(ctx, {}, None)["money"] == -15
    assert any("$15" in n for n in d.judge(ctx)["notes"])
    assert "Bay Aquarium" in d.handout()["sections"][-2]["heading"]


def test_spot_words_are_not_remembering():
    """在水族館說 aquarium，不算記得 Hana 週末要去水族館；說 turtle（她的夢想）才算。"""
    ctx = DateContext(partner="Hana", week=4, known=["weekend", "dream"])
    DATE.before_turn(ctx, "Wow, this aquarium is so big!")
    assert not ctx.remembered
    DATE.before_turn(ctx, "You want to take care of sea turtles one day, right?")
    assert ctx.remembered == "dream"
