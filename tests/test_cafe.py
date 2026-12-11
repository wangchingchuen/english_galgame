"""打工（咖啡店收銀）：解析玩家的話、複誦、價錢、改主意、小費和一天一次。"""
import random

import pytest

from engine.profile import Profile
from scenes.cafe.scene import (SCENE, CafeContext, amounts, handle, price, random_order, read_sentence,
                               words_to_digits)

ORDER = {"drink": "latte", "size": "medium", "milk": "oat", "temp": "iced", "extra": "none", "place": "togo"}


def ctx(order=None, change=None) -> CafeContext:
    o = dict(order or ORDER)
    return CafeContext(order=o, original=dict(o), change=change)


@pytest.mark.parametrize("text,cents", [
    ("That'll be $5.00, please.", 500), ("It's 4.75.", 475), ("Five fifty, please.", 550),
    ("five dollars and fifty cents", 550), ("That's 6 dollars.", 600), ("four seventy-five", 475),
    ("$3", 300), ("It comes to three dollars fifty", 350), ("4.5 please", 450),
])
def test_amounts(text, cents):
    assert cents in amounts(text)


def test_amounts_ignore_plain_numbers():
    assert amounts("One medium latte, order number 42.") == []
    assert words_to_digits("seventy-five, please") == "75, please"


def test_options_are_questions_not_values():
    found, asked = read_sentence("What size would you like, small, medium or large?")
    assert "size" not in found and "size" in asked
    found, asked = read_sentence("Hot or iced?")
    assert "temp" not in found and "temp" in asked
    found, _ = read_sentence("A hot chocolate, okay.")
    assert found == {"drink": "hot_chocolate"}  # hot 不算冷熱
    found, _ = read_sentence("One matcha latte.")
    assert found["drink"] == "matcha"


def test_full_order_readback_and_price():
    c = ctx()
    handle(c, "Hi, welcome! What can I get for you?")
    assert "drink" in c.asked
    handle(c, "Sure, what size? And what kind of milk?")
    assert {"size", "milk"} <= set(c.new_asked)
    handle(c, "So that's a medium iced latte with oat milk, to go. Is that right?")
    assert c.readback_ok and not c.mistakes and "correctly" in c.event
    handle(c, "Great, that'll be five dollars, please. Thank you!")
    assert price(ORDER) == 500 and c.paid and c.just_paid
    reply = SCENE.scripted_reply(c)
    assert "$5.00" in reply.line and c.tip == 3  # 基本 1 + 有禮貌 + 沒出錯


def test_wrong_readback_and_wrong_price_cost_tip():
    c = ctx()
    handle(c, "Hello, what would you like?")
    handle(c, "OK, a large iced latte with oat milk to go?")
    assert not c.readback_ok and c.mistakes == 1 and "large" in c.event and "medium" in c.event
    handle(c, "Sorry, a medium iced latte with oat milk, to go.")
    assert c.readback_ok
    handle(c, "That's $6.00.")
    assert not c.paid and c.mistakes == 2 and "wrong" in c.event
    handle(c, "Sorry, $5.00.")
    assert c.paid and c.tip == 1  # 出錯沒有 +1；sorry 講兩次只算一種禮貌說法


def test_price_before_order_complete_is_rejected():
    c = ctx()
    handle(c, "Hi! A latte? That's $4.00.")
    assert not c.paid and "not right yet" in c.event


def test_change_of_mind_after_first_correct_readback():
    c = ctx(change=("size", "large"))
    handle(c, "Hi, what can I get you?")
    handle(c, "One medium iced latte with oat milk, to go, right?")
    assert c.changed and c.order["size"] == "large" and "change your mind" in c.event
    handle(c, "No problem, a large then. That's five fifty.")
    assert c.paid and c.price_ok


def test_defaults_americano_and_hot_chocolate():
    o = {"drink": "americano", "size": "small", "milk": "none", "temp": "hot", "extra": "none", "place": "here"}
    c = ctx(o)
    handle(c, "Hi, what would you like?")
    handle(c, "A small hot americano, for here. That's three dollars.")
    assert c.readback_ok and c.paid
    o2 = {"drink": "hot_chocolate", "size": "large", "milk": "whole", "temp": "hot", "extra": "vanilla", "place": "togo"}
    c2 = ctx(o2)
    handle(c2, "Hi!")
    handle(c2, "So a large hot chocolate with vanilla, to go. $5.00, please.")
    assert c2.paid and price(o2) == 500


def test_random_orders_are_valid():
    rng = random.Random(3)
    for _ in range(200):
        o = random_order(rng)
        assert 300 <= price(o) <= 700
        if o["drink"] == "hot_chocolate":
            assert o["temp"] == "hot"


def test_profile_delta_and_once_per_day(tmp_path):
    p = Profile(tmp_path / "p.json")
    assert SCENE.available(p)[0]
    c = ctx()
    for line in ["Hi, what can I get you, please?", "A medium iced latte with oat milk, to go?", "$5.00. Thank you!"]:
        handle(c, line)
    out = SCENE.judge(c)
    assert out["completed"] == out["total_items"] and out["pay"] == 15
    delta = SCENE.profile_delta(c, out, None)
    assert delta["money"] == 15 and delta["relationships"] == {"Jordan": 1}
    p.apply(delta, {"scene": "cafe", "title": SCENE.title, "completed": 8, "total": 8})
    ok, why = SCENE.available(p)
    assert p.data["money"] == 135 and not ok and why.startswith("今天已經上過班了")   # 錢夠多：不能加班
    p.end_day(rng=random.Random(0), chance=0)
    assert SCENE.available(p)[0]


def test_unfinished_shift_pays_half():
    c = ctx()
    handle(c, "Hi, what would you like?")
    out = SCENE.judge(c)
    assert out["pay"] == 6 and SCENE.profile_delta(c, out, None)["money"] == 6


def test_snapshot_register():
    c = ctx()
    handle(c, "Hi! What can I get you?")
    handle(c, "A medium latte. Hot or iced?")
    snap = SCENE.snapshot(c)
    rows = {r["label"]: r["value"] for r in snap["panel"]["rows"]}
    assert rows["飲料 Drink"] == "latte" and rows["大小 Size"] == "medium" and snap["panel"]["total"] == "$4.50"
    temp = [i for i in snap["objectives"]["items"] if i["label"].startswith("冷熱")][0]
    assert temp["active"] and not temp["done"]
    assert "iced" in SCENE.brief(c) and snap["handout"]["button"] == "菜單 Menu"
