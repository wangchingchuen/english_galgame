"""多人場景：導演、派對、小組討論（不呼叫模型：Runner.run 換成假的）。"""
import asyncio
from types import SimpleNamespace

import pytest

import ai.group as group
from ai.group import GroupScene, clean_line, open_scene
from ai.session import Scene
from engine.profile import Profile
from scenes import get
from scenes.group import named
from scenes.groupwork.scene import decided_idea, find_ideas
from scenes.party.scene import asked_topics, player_name

PARTY, WORK = get("party"), get("groupwork")


# ---------- 導演的規則 ----------
def test_director_rules():
    c = PARTY.new_context()
    c.last_speaker = "Kofi"
    assert named("Hana and sofia, hi!", PARTY.cast) == ["Hana", "Sofia"]
    assert PARTY.direct(c, "Sofia, where are you from?") == ["Sofia"]
    assert PARTY.direct(c, "What do you guys study?") == ["Sofia", "Kofi"]   # 剛說話的人排後面
    assert PARTY.direct(c, "Where are you from?") == ["Kofi"]               # 「你」= 剛剛說話的人
    assert PARTY.direct(c, "I love this rice.") is None                     # 交給導演 Agent
    assert "Hana" not in PARTY.director_choices(c)                           # 害羞的人不會被派


def test_clean_line_keeps_only_own_words():
    assert clean_line("[happy] Nice! Kofi: Yeah, welcome!", "Sofia", ["Kofi", "Hana"]) == "[happy] Nice!"
    assert clean_line("I'm from Osaka.\nNew student: cool", "Hana", ["Sofia"]) == "I'm from Osaka."
    assert clean_line("Kofi: I love rice.", "Kofi", ["Sofia"]) == "Kofi: I love rice."  # 自己的名字交給 parse_reply


# ---------- 派對 ----------
def test_party_parsing():
    assert asked_topics("Where are you from?") == ["home"]
    assert asked_topics("What's your major, and what do you do for fun?") == ["major", "hobby"]
    assert asked_topics("I'm from Taiwan.") == []
    assert player_name("Hi, I'm Amy!") == "Amy" and player_name("I'm Sorry") is None
    assert player_name("My name is Kevin.") == "Kevin"


def test_party_flow_and_profile(tmp_path):
    c = PARTY.new_context()
    c.last_speaker = "Sofia"
    PARTY.before_turn(c, "Hi everyone, I'm Amy, an exchange student from Taiwan.")
    assert c.introduced and c.name == "Amy"
    PARTY.before_turn(c, "Kofi, where are you from?")
    assert "Accra" in PARTY.brief_for(c, "Kofi")
    PARTY.after_line(c, "Kofi", "I'm from Accra, in Ghana!")
    c.last_speaker = "Kofi"
    PARTY.before_turn(c, "Oh really? What do you do for fun?")
    assert c.follow_up and c.topics == ["hobby"]
    PARTY.after_line(c, "Kofi", "I cook a lot. Try my jollof rice!")
    PARTY.before_turn(c, "What about you, Hana? Where are you from?")
    PARTY.after_line(c, "Hana", "Um... I'm from Japan.")      # 沒問的事（主修）說了也不算
    assert c.learned == {"Sofia": [], "Kofi": ["home", "hobby"], "Hana": ["home"]}
    PARTY.before_turn(c, "It was really nice talking to you, but I have to go. Bye!")
    assert c.finished and c.polite_leave
    assert [n for n, _ in PARTY.scripted_lines(c)] == ["Sofia", "Kofi", "Hana"]
    out = PARTY.judge(c)
    assert out["completed"] == 5 and out["total_items"] == 6   # 沒認識 Sofia
    p = Profile(tmp_path / "p.json")
    delta = PARTY.profile_delta(c, out, None)
    p.apply(delta, {"scene": "party"})
    assert p.data["relationships"] == {"Kofi": 2, "Hana": 1}
    assert p.data["known"] == {"Kofi": ["home", "hobby"], "Hana": ["home"]}
    assert not PARTY.available(p)[0]   # 一天一次


def test_saying_nice_to_meet_you_first_does_not_end():
    c = PARTY.new_context()
    PARTY.before_turn(c, "Bye! Nice to meet you.")  # 第一句不算離開
    assert not c.finished


# ---------- 小組討論 ----------
def test_groupwork_ideas():
    assert find_ideas("We could put plants on the roof of the library.") == ["green_roof"]
    assert find_ideas("Maybe paint the roofs white?") == ["cool_roof"]
    assert find_ideas("Trees or green roofs?") == ["trees", "green_roof"]
    assert decided_idea("Trees are slow, so let's go with the white roofs.") == "cool_roof"
    assert decided_idea("I like trees.") is None


def test_groupwork_needs_everyone_then_objects_once():
    c = WORK.new_context()
    WORK.before_turn(c, "I think we should plant more trees, because they give shade.")
    assert c.shared and c.my_idea == "trees"
    WORK.after_line(c, "Kofi", "Yes! Trees give shade.")
    WORK.after_line(c, "Sofia", "I'd like a green roof on the library.")
    WORK.before_turn(c, "Let's go with trees.")
    assert not c.finished and "Hana" in c.script[0][1].line         # 還沒聽 Hana 的
    WORK.after_line(c, "Hana", "Um, maybe we can paint the roofs a light color?")
    WORK.before_turn(c, "Let's go with trees.")
    assert not c.finished and "years" in c.script[0][1].line        # 不符合任務卡：反對一次
    WORK.before_turn(c, "I still think we should go with trees.")
    assert c.decided == "trees" and c.decision_reason             # 堅持就照玩家的；理由之前說過
    out = WORK.judge(c)
    assert out["grade"] == 67 and not out["items"][4]["ok"]


def test_groupwork_best_decision():
    c = WORK.new_context()
    for who, line in [("Kofi", "Trees!"), ("Sofia", "A green roof."), ("Hana", "Light color roofs, maybe.")]:
        WORK.after_line(c, who, line)
    WORK.before_turn(c, "I think we should paint the roofs white. Trees are nice, but I'm not sure, they take years to grow.")
    assert c.disagreed and c.weak == ["Kofi"]
    WORK.before_turn(c, "So let's go with the light roofs, because it's cheap and fast.")
    assert c.decided == "cool_roof" and c.script[0][0] == "Hana"
    out = WORK.judge(c)
    assert out["completed"] == 6
    assert WORK.profile_delta(c, out, None)["grade"] == {"ENV 101": 100}


# ---------- GroupScene（假的模型） ----------
@pytest.fixture
def fake_runner(monkeypatch):
    calls = []

    async def run(agent, inp, context=None, max_turns=1):
        calls.append(agent.name)
        text = "Kofi" if agent.name == "Director" else f"[happy] Hi, I'm {agent.name}! New student: hello"
        return SimpleNamespace(final_output=text, context_wrapper=SimpleNamespace(usage=SimpleNamespace(total_tokens=10)))

    monkeypatch.setattr(group.Runner, "run", run)
    return calls


async def collect(scene, text):
    return [ev async for ev in scene.turn(text)]


def test_group_scene_turn(fake_runner):
    s = open_scene("ollama", "party")
    assert isinstance(s, GroupScene) and isinstance(open_scene("ollama", "cafe"), Scene)
    assert s.greeting()["speaker"] == "Sofia" and s.greeting()["voice"] == "bf_isabella"
    evs = asyncio.run(collect(s, "Sofia and Hana, nice to meet you!"))
    lines = [e for e in evs if e["type"] == "clerk"]
    assert [e["speaker"] for e in lines] == ["Sofia", "Hana"] and lines[1]["voice"] == "af_nicole"
    assert lines[0]["line"] == "Hi, I'm Sofia!"                   # 幫玩家講的話切掉了
    assert s.history_for("Hana")[-2] == {"role": "user", "content": "Sofia: Hi, I'm Sofia!"}
    evs = asyncio.run(collect(s, "I love the rice."))               # 規則判斷不了 → 導演 Agent
    assert fake_runner[-2:] == ["Director", "Kofi"]
    assert any(e["type"] == "tool" and e["name"] == "director" and e["args"]["by"] == "agent" for e in evs)
    evs = asyncio.run(collect(s, "我要走了"))                       # 中文：不呼叫模型
    assert [e for e in evs if e["type"] == "clerk"][-1]["speaker"] == "Kofi" and evs[-1]["type"] == "usage" and fake_runner[-1] == "Kofi" and len(fake_runner) == 4


def test_group_scene_scripted_goodbye(fake_runner):
    s = open_scene("ollama", "party")
    asyncio.run(collect(s, "Hi, I'm Amy."))
    evs = asyncio.run(collect(s, "Thanks, I have to go. Bye!"))
    assert [e["speaker"] for e in evs if e["type"] == "clerk"] == ["Sofia", "Kofi"] and evs[-1]["type"] == "scene_over"


def test_member_can_invite_the_quiet_one(monkeypatch):
    """角色點名問害羞的人（「Hana, what do you think?」）→ 這一句 Hana 也會回答；句中多出來的表情標籤拿掉。"""
    calls = []

    async def run(agent, inp, context=None, max_turns=1):
        calls.append(agent.name)
        text = {"Sofia": "[happy] Good point! Hana, what do you think?",
                "Hana": "[thinking] Um, maybe light roofs. [happy] They are cheap."}.get(agent.name, "[happy] Sure.")
        return SimpleNamespace(final_output=text, context_wrapper=SimpleNamespace(usage=SimpleNamespace(total_tokens=5)))

    monkeypatch.setattr(group.Runner, "run", run)
    s = open_scene("ollama", "groupwork")
    evs = asyncio.run(collect(s, "Sofia, what is your idea?"))
    lines = [e for e in evs if e["type"] == "clerk"]
    assert [e["speaker"] for e in lines] == ["Sofia", "Hana"]
    assert lines[1]["line"] == "Um, maybe light roofs. They are cheap."
    assert s.ctx.heard == ["Hana"] and not s.ctx.invited_by
