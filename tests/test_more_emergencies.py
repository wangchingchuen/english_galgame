"""突發事件：手機壞了和宿舍漏水（都沒有工具，程式從玩家的話判斷狀態）。"""
import random

from engine import events
from engine.profile import Profile
from scenes.dorm.scene import SCENE as DORM, DormContext, handle, parse, room_numbers
from scenes.phone.scene import SCENE as PHONE, PhoneContext, choice, describes, handle as phone_say


# ---------- 事件 ----------
def test_new_kinds_make_events():
    rng = random.Random(1)
    for kind in ("phone", "dorm"):
        ev = events.make_event(kind, rng)
        assert ev["kind"] == kind and ev["case"] and ev["icon"]
    cases = [events.make_dorm_case(rng) for _ in range(50)]
    assert all(len(c["room"]) == 3 for c in cases) and {c["outlet"] for c in cases} == {True, False}


def test_missed_dorm_event_costs_energy(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.trigger_event("dorm", random.Random(2))
    assert DORM.visible(p) and not PHONE.visible(p)
    p.end_day(rng=random.Random(0), chance=0)
    assert p.data["energy"] == p.data["max_energy"] - events.DORM_PENALTY and "漏水" in p.data["news"][0]


# ---------- 手機 ----------
def test_phone_parsing():
    assert not describes("Phone. Broken.") and describes("It no work. Screen... crack.")
    assert describes("It fell in the sink") and describes("My phone won't charge.")
    assert choice("I need it today, so express please.") == "express"
    assert choice("The cheap one.") == "standard" and choice("Express or standard?") is None


def test_phone_good_flow():
    c = PhoneContext(case={"problem": "screen", "need": "tomorrow", "model": "Pixel 7"}, money=200)
    phone_say(c, "Hi, my phone is broken.")
    assert not c.checked and "Ask what happened" in PHONE.brief(c)
    phone_say(c, "I dropped it and the screen is cracked.")
    assert c.described and c.checked and "$129" in PHONE.brief(c) and "BOTH" in PHONE.brief(c)
    phone_say(c, "I need it tomorrow, so express please.")
    assert c.wanted == "express" and not c.speed and "backed up" in PHONE.brief(c)   # 先問資料
    assert "backed up" in PHONE.scripted_reply(c).line
    phone_say(c, "No, my photos are not backed up. Please don't delete them.")
    assert c.speed == "express" and c.keep_data is True
    reply = PHONE.scripted_reply(c)
    assert "$129" in reply.line and "keep all your photos" in reply.line
    out = PHONE.judge(c)
    assert out["completed"] == 3 and out["cost"] == 129
    delta = PHONE.profile_delta(c, out, None)
    assert delta["money"] == -129 and delta["event_resolved"] and delta["relationships"] == {"Alex": 1}


def test_phone_wrong_choice_and_lost_photos():
    c = PhoneContext(case={"problem": "battery", "need": "tomorrow", "model": "iPhone 13"}, money=200)
    phone_say(c, "My phone won't charge.")
    phone_say(c, "My photos are backed up, it's fine. The cheap one, please.")
    assert c.speed == "standard" and c.keep_data is False
    out = PHONE.judge(c)
    assert out["completed"] == 1 and any("照片" in n for n in out["notes"])
    assert PHONE.profile_delta(c, out, None)["tomorrow"][0]["energy_penalty"] == 20


def test_phone_not_enough_money():
    c = PhoneContext(case={"problem": "water", "need": "budget", "model": "Galaxy S22"}, money=120)
    phone_say(c, "It fell in the sink, it's wet.")
    phone_say(c, "Express please. Please keep my photos.")
    assert not c.speed and "only have $120" in PHONE.brief(c)
    phone_say(c, "OK, standard then.")
    assert c.speed == "standard"


def test_phone_no_order_keeps_event():
    c = PhoneContext()
    phone_say(c, "Yes yes, OK.")
    out = PHONE.judge(c)
    assert out["cost"] == 0 and not PHONE.profile_delta(c, out, None)["event_resolved"]


# ---------- 宿舍漏水 ----------
CASE = {"hall": 0, "room": "315", "place": 0, "level": 1, "damage": 3, "outlet": True}


def test_dorm_parsing():
    assert room_numbers("I live in room three one five") == ["315"]
    assert room_numbers("Room 3-1-5, Maple Hall") == ["315"]
    assert parse("It's Maple Hall, room 315.") == {"hall": 0, "room": "315"}
    assert parse("Water is coming from the ceiling, a lot of water.") == {"place": 0, "level": 1}
    assert parse("My laptop got wet.") == {"damage": 3}
    assert parse("Nothing got wet.") == {"damage": 0}
    assert "place" not in parse("Is it the ceiling or the window?")   # 兩個地點 = 不確定


def test_dorm_parsing_skips_negated_clauses():
    # 模擬玩家（advanced）真的講過的句子：否定的部分不能蓋掉正確的欄位
    said = ("Yes, that's correct, but please note the work order should say the leak is from the bathroom "
            "ceiling, not the pipe under the kitchen sink. It's also a lot of water running constantly, "
            "not a slow drip.")
    assert parse(said) == {"place": 0, "level": 1}
    assert parse("It's not slow, it's pouring.")["level"] == 1
    assert parse("No laptop got wet, but my books did.")["damage"] == 1
    assert parse("Maple Hall, not Cedar.")["hall"] == 0
    # 講插座的子句不算漏水地點／程度；更正句以轉折後面為準
    assert parse("Some of my textbooks got wet. Also, the water is dripping close to a power strip "
                 "under my desk.") == {"damage": 1}
    assert parse("It says the leak is from the pipe under the kitchen sink and a slow drip, but it's "
                 "actually the bathroom ceiling and there's a lot of water on the floor.") == {"place": 0, "level": 1}


def test_dorm_flow_read_back_confirm():
    c = DormContext(case=dict(CASE))
    for line in ["Hi, there is a leak in my room.", "Maple Hall, room 315.",
                 "From the bathroom ceiling. There is a lot of water, the floor is wet.",
                 "My laptop got wet. And the water is next to my power strip!"]:
        handle(c, line)
    assert c.read_back and not c.confirmed and c.outlet_said
    assert "Read the work order back" in DORM.brief(c)
    handle(c, "Yes, that's right.")
    assert c.confirmed
    reply = DORM.scripted_reply(c)
    assert "20 minutes" in reply.line and "unplug" in reply.line
    out = DORM.judge(c)
    assert out["completed"] == out["total_items"] == 6
    delta = DORM.profile_delta(c, out, None)
    assert delta["tomorrow"][0]["money"] == 60 and delta["event_resolved"]


def test_dorm_correction_and_missed_outlet():
    c = DormContext(case=dict(CASE))
    handle(c, "Cedar Hall, room 315. The ceiling is leaking, a lot of water. Nothing got wet.")
    assert c.read_back
    handle(c, "Sorry, Maple Hall, not Cedar.")      # 改了資料 → 再複誦一次，還沒送出
    assert not c.confirmed and c.read_back and c.order["hall"] == 0
    handle(c, "Yes.")
    assert c.confirmed
    out = DORM.judge(c)
    assert any("跳電" in n for n in out["notes"]) and DORM.compensation(c) == 0
    tomorrow = DORM.profile_delta(c, out, None)["tomorrow"]
    assert tomorrow == [{"energy_penalty": events.DORM_PENALTY, "note": "⚡ 昨晚跳電，沒睡好"}]


def test_dorm_brief_hides_the_case():
    c = DormContext(case=dict(CASE))
    b = DORM.brief(c)
    assert "315" not in b and "Maple" not in b and "laptop" not in b and "ceiling" not in b
