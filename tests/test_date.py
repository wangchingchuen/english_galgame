"""戀愛線：約會對象、長期記憶（驗證）、告白由程式決定（不呼叫模型）。"""
import asyncio
from types import SimpleNamespace

import pytest

import ai.memory as memory
import ai.session as session
from ai.group import open_scene
from engine.profile import Profile
from scenes import get
from scenes.date.scene import CONFESS_AT, choose_partner

DATE = get("date")


def make_profile(tmp_path, **kw) -> Profile:
    p = Profile(tmp_path / "profile.json")
    p.data.update(kw)
    return p


def play(d, ctx, lines, reply="I want to work with sea turtles at an aquarium."):
    for t in lines:
        d.before_turn(ctx, t)
        if (fixed := d.scripted_reply(ctx)) is not None:
            d.after_reply(ctx, fixed.line)
        else:
            d.after_reply(ctx, reply)


# ---------- 對象 ----------
def test_partner_choice():
    assert choose_partner({"relationships": {"Sofia": 1}}) is None
    assert choose_partner({"relationships": {"Sofia": 2, "Kofi": 3}}) == "Kofi"
    tie = {"relationships": {"Sofia": 2, "Hana": 2}, "known": {"Hana": ["home", "hobby"], "Sofia": ["home"]}}
    assert choose_partner(tie) == "Hana"                                   # 同分：知道比較多他的事
    assert choose_partner({"relationships": {"Kofi": 9}, "romance": {"partner": "Hana"}}) == "Hana"


def test_menu_card_and_binding(tmp_path):
    p = make_profile(tmp_path)
    ok, why = DATE.available(p)
    assert not ok and "關係" in why and DATE.card(p)["npc"] == "？"
    p.data.update(relationships={"Kofi": 2}, player_name="Amy")
    assert DATE.available(p)[1] == "課表：今天星期一沒有"                  # 第 1 天是星期一
    p.data["day"] = 6
    assert DATE.available(p) == (True, "") and DATE.card(p)["npc"] == "Kofi"
    d = DATE.for_profile(p)
    assert d is not DATE and DATE.npc == "Sofia"                            # 註冊表裡的不會被改到
    assert d.npc == "Kofi" and d.voice == "am_adam" and d.intro()["male"] is True and d.intro()["person"] == "kofi"
    assert d.skill.meta["greeting"].startswith("Hey, Amy, you made it!")
    p.data["money"] = 3
    assert DATE.available(p)[0] is False


def test_scene_uses_the_bound_partner(tmp_path):
    p = make_profile(tmp_path, relationships={"Hana": 3})
    s = open_scene("ollama", "date", p)
    assert s.defn.npc == "Hana" and s.greeting()["speaker"] == "Hana" and s.ctx.partner == "Hana"
    assert s.ctx.rel_before == 3 and s.ctx.dates_before == 0


# ---------- 約會的流程 ----------
def test_good_second_date_and_confession_succeeds(tmp_path):
    p = make_profile(tmp_path, relationships={"Hana": 4}, dates={"Hana": 1}, known={"Hana": ["home", "hobby"]},
                     memories={"Hana": ["The student is from Taichung."]})
    d = DATE.for_profile(p)
    c = d.new_context(p)
    play(d, c, ["Hi Hana!", "Did you draw any new comics this week?", "I'm from Taichung and I love bubble tea.",
                "What's your dream for the future?", "Wow, that sounds amazing!",
                "Would you like to go to the aquarium together next weekend?"])
    assert c.remembered == "hobby" and c.learned[0] == "dream" and c.next_date and c.points == 6 and c.gain == 2
    play(d, c, ["Hana, I really like you."])
    assert c.confessed == "yes" and c.finished and c.affection >= CONFESS_AT
    out = d.judge(c)
    assert out["completed"] == 8 and any("在一起" in n for n in out["notes"])
    delta = d.profile_delta(c, out, None)
    assert delta["romance"] == {"partner": "Hana", "day": 1} and delta["relationships"] == {"Hana": 2}
    p.apply(delta, {"scene": "date"})
    assert p.data["romance"]["partner"] == "Hana" and p.data["dates"]["Hana"] == 2
    assert choose_partner({**p.data, "relationships": {"Kofi": 99}}) == "Hana"


def test_early_confession_is_kindly_turned_down(tmp_path):
    p = make_profile(tmp_path, relationships={"Sofia": 2})
    d = DATE.for_profile(p)
    c = d.new_context(p)
    play(d, c, ["Hello!", "I like you."])
    assert c.confessed == "no" and not c.finished and d.scripted_reply(c).emotion == "sorry"
    play(d, c, ["I like you so much."])
    assert c.confessed == "again"
    notes = " ".join(d.judge(c)["notes"])
    assert "先多約會一次" in notes and "romance" not in d.profile_delta(c, d.judge(c), None)


def test_not_a_confession():
    d = DATE
    c = d.new_context(None)
    play(d, c, ["Hi!", "I like your camera, it's so cool. I like your photos."])
    assert c.confessed == "" and not c.finished


def test_goodbye_is_scripted_and_ends(tmp_path):
    p = make_profile(tmp_path, relationships={"Kofi": 2}, player_name="Amy")
    d = DATE.for_profile(p)
    c = d.new_context(p)
    play(d, c, ["Hey Kofi!", "Can we do this again next Saturday?", "Thank you for today, I had a great time. Bye!"])
    assert c.finished and c.polite_leave and d.scripted_reply(c).line.startswith("See you, Amy! I'm already planning")


def test_learned_needs_the_fact_in_his_reply():
    c = DATE.new_context(None)
    DATE.before_turn(c, "What is your dream?")
    DATE.after_reply(c, "Hmm, that's a secret!")                   # 沒有真的說 → 不算知道
    assert c.learned == []
    DATE.before_turn(c, "Come on, what is your dream?")
    DATE.after_reply(c, "I want to design a library in Milan.")
    assert c.learned == ["dream"] and c.deep


def test_remembering_does_not_trigger_on_the_lake():
    c = DATE.new_context(None)
    c.known = ["weekend"]                                          # Sofia 週末去 Silver Lake 健行
    DATE.before_turn(c, "The lake is so pretty today.")
    assert not c.remembered
    DATE.before_turn(c, "How was your hike?")
    assert c.remembered == "weekend"


def test_partner_mentions_a_memory():
    c = DATE.new_context(None)
    c.memories = ["The student loves bubble tea."]
    DATE.before_turn(c, "Hi!")
    assert "ask about ONE of these" in DATE.brief(c)
    DATE.after_reply(c, "Hi! Did you get bubble tea again this week?")
    assert c.mem_used == "The student loves bubble tea."


# ---------- 長期記憶：驗證 ----------
SAID = "Hi Sofia! I'm from Taichung. I love swimming and bubble tea. My sister is a nurse."


def test_memory_validation():
    v = memory.validate
    assert v("- The student is from Taichung.", SAID) == "The student is from Taichung."
    assert v("- The student likes to swim.", SAID) == "The student likes to swim."            # swimming / swim
    assert v("- The student has a sister who is a nurse", SAID) == "The student has a sister who is a nurse."
    assert v("- The student likes sushi.", SAID) is None                    # 沒說過：模型編的
    assert v("- The student is from Taipei.", SAID) is None
    assert v("- Sofia is from Milan.", SAID) is None                        # 不是玩家的事
    assert v("- The student likes Sofia.", SAID) is None
    assert v("- The student asked where Sofia is from?", SAID) is None
    assert v("- none", SAID) is None
    assert v("- The student is from Taichung.", SAID, ["The student is from Taichung, Taiwan."]) is None  # 重複


def test_memory_pick_limits():
    raw = "\n".join(["- The student is from Taichung.", "- The student likes sushi.", "- The student loves swimming.",
                     "- The student is from Taichung!", "- The student loves bubble tea.", "- The student has a sister."])
    assert memory.pick(raw, SAID) == ["The student is from Taichung.", "The student loves swimming.",
                                      "The student loves bubble tea."]


def test_memory_saved_after_scene(tmp_path, monkeypatch):
    """場景結束：記憶 Agent 的輸出驗證過才存，存在對象的名下；評分照常。"""
    async def run(agent, inp, context=None, max_turns=1):
        out = "- The student is from Taichung.\n- The student owns a dog." if agent.name == "Memory" else None
        return SimpleNamespace(final_output=out)

    async def fake_eval(*a, **k):
        return {"fluency": 1, "politeness": 1, "accuracy": 0, "vocab": ["ice cream"], "tips": [], "summary": "好"}

    monkeypatch.setattr(memory.Runner, "run", run)
    monkeypatch.setattr(session, "evaluate", fake_eval)
    monkeypatch.setenv("EVAL_PROVIDER", "ollama")
    p = make_profile(tmp_path, relationships={"Sofia": 2})
    s = open_scene("ollama", "date", p)
    s.transcript += [("PLAYER", "Hi! I'm from Taichung."), ("NPC", "Oh nice!")]
    r = asyncio.run(s.finish())
    assert r["memories"] == {"Sofia": ["The student is from Taichung."]} and r["score"]["fluency"] == 1
    assert p.data["memories"]["Sofia"] == ["The student is from Taichung."] and p.data["dates"]["Sofia"] == 1
    assert p.data["money"] == pytest.approx(120 - 8)


def test_profile_memory_cap_and_dedupe(tmp_path):
    p = make_profile(tmp_path)
    for i in range(10):
        p.apply({"memories": {"Kofi": [f"The student likes thing{i}.", "The student is from Taichung."]}}, {})
    m = p.data["memories"]["Kofi"]
    assert len(m) == 8 and m.count("The student is from Taichung.") == 1
