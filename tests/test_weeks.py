"""10 週的學期：每週的單元（講義、上課題目、考題）、小組討論任務卡、每週的上課成績。全部不呼叫模型。"""
import pytest

import scenes
from engine import calendar
from engine.profile import Profile
from scenes.classroom.scene import ClassContext, lookup_handout_logic
from scenes.classroom.units import LAST_WEEK, UNITS, unit_for_week
from scenes.groupwork.scene import decided_idea, find_ideas, idea_re
from scenes.groupwork.tasks import TASKS, task_for_week

CLASS, WORK = scenes.get("classroom"), scenes.get("groupwork")


def at(tmp_path, day: int) -> Profile:
    p = Profile(tmp_path / "p.json")
    p.data["day"] = day
    return p


# ---------- 單元 ----------
def test_ten_units_with_handouts_and_questions():
    assert sorted(UNITS) == list(range(1, 11)) and LAST_WEEK == calendar.WEEKS == 10
    assert calendar.week(calendar.MIDTERM_DAY) == 5 and calendar.week(calendar.FINAL_DAY) == 10
    for w, u in UNITS.items():
        assert len(u.questions) == 3 and u.sections and all(s["text"] for s in u.sections), w
        assert u.review == (w in (5, 10))
        if not u.review:
            assert u.exam and u.summary and u.handout_title.startswith("Handout · ")
            assert all(len(i.groups) >= i.need for i in u.exam)
    review = {q.text for q in UNITS[5].questions}
    assert review <= {q.text for w in (1, 2, 3, 4) for q in UNITS[w].questions}
    assert [s["heading"] for s in UNITS[10].sections] == [f"Week {w} · {UNITS[w].title}" for w in (6, 7, 8, 9)]
    assert unit_for_week(0) is UNITS[1] and unit_for_week(12) is UNITS[10]


def test_classroom_follows_the_week(tmp_path):
    assert CLASS.for_profile(None) is CLASS and CLASS.unit.week == 1
    wk3 = CLASS.for_profile(at(tmp_path, 15))                        # 第 3 週星期一
    assert wk3.unit.title == "Water in the City" and "week 3" in wk3.skill.meta["greeting"]
    assert "water in the city" in wk3.skill.meta["greeting"] and "第 3 週" in wk3.subtitle
    assert "第 3 週" in CLASS.card(at(tmp_path, 15))["subtitle"]
    ctx = wk3.new_context()
    assert ctx.questions[0].text.startswith("Why do city streets flood")
    snap = wk3.snapshot(ctx)
    assert snap["handout"]["title"] == "Handout · Water in the City"
    assert "sponge" in lookup_handout_logic("what is a sponge city", ctx.unit).lower()
    assert "not in today's handout" in lookup_handout_logic("urban heat island night", ctx.unit)
    assert "Water in the City" in wk3.brief(ctx)
    review = CLASS.for_profile(at(tmp_path, 29))                     # 第 5 週：期中複習
    assert "midterm" in review.skill.meta["greeting"] and "weeks 1 to 4" in review.skill.meta["greeting"]
    assert "final exam" in CLASS.for_profile(at(tmp_path, 64)).skill.meta["greeting"]


def test_class_grade_is_the_average_of_weekly_bests(tmp_path):
    p = at(tmp_path, 15)
    ctx = ClassContext(unit=UNITS[3])
    ctx.current, ctx.verdicts = 3, ["correct", "correct", "partial"]
    out = CLASS.judge(ctx)
    delta = CLASS.profile_delta(ctx, out, None)
    assert out["week"] == 3 and delta["class_week"] == 3 and out["grade"] == 83
    rec = {"scene": "classroom", "title": "x", "completed": 3, "total": 3}
    p.apply(delta, rec)
    p.apply({"grade": {"ENV 101": 50}, "class_week": 3}, rec)        # 同一週比較差的那次不算
    p.apply({"grade": {"ENV 101": 67}, "class_week": 4}, rec)
    assert p.data["class_weeks"] == {"3": 83, "4": 67}
    assert calendar.report(p.data)["ENV 101"]["class"] == 75


# ---------- 考試 ----------
def test_exams_draw_from_their_half_of_the_course():
    mid, fin = scenes.get("midterm").spec, scenes.get("final").spec
    mid_q = next(p for p in mid.parts if p.key == "content")
    fin_q = next(p for p in fin.parts if p.key == "content")
    assert mid_q.questions[0].startswith("Can you explain why cities are often hotter")   # 重播劇本用第 0 題
    assert len(mid_q.questions) == len(mid_q.rubrics) == 5 and len(fin_q.questions) == len(fin_q.rubrics) == 4
    assert fin_q.questions[0].startswith("Why do cities need to change where their energy")
    assert {c["heading"][:5] for c in mid.hint_card[:4]} == {"第 1 週", "第 2 週", "第 3 週", "第 4 週"}


@pytest.mark.parametrize("week, answer", [
    (2, "Most pollution comes from cars and factories, and PM2.5 can cause asthma and lung disease."),
    (3, "The ground is covered with concrete, so rain can't soak in. A sponge city uses rain gardens."),
    (4, "Landfills take a lot of space and make methane. People can reduce plastic and recycle."),
    (7, "Cars cause traffic jams and pollution. People can take the MRT or ride a YouBike."),
    (8, "Food that travels far makes more CO2. Students can eat local food and less meat."),
    (9, "Mitigation means reducing the causes, like renewable energy. Adaptation means preparing, like sea walls."),
])
def test_exam_keywords_accept_a_good_answer(week, answer):
    item = UNITS[week].exam[0]
    hit = sum(1 for g in item.groups if g.search(answer))
    assert hit >= item.need


# ---------- 小組討論 ----------
@pytest.mark.parametrize("week", sorted(TASKS))
def test_every_task_card_is_consistent(week):
    task = TASKS[week]
    owners = {v["owner"]: k for k, v in task.ideas.items()}
    assert set(owners) == {"Kofi", "Sofia", "Hana", None}
    assert task.ideas[owners["Hana"]]["fits"] and task.ideas[owners[None]]["fits"]
    assert not task.ideas[owners["Kofi"]]["fits"] and not task.ideas[owners["Sofia"]]["fits"]
    assert task.ideas[owners["Kofi"]]["con"] and task.ideas[owners["Sofia"]]["con"]
    rx = idea_re(task)
    for name in ("Kofi", "Sofia", "Hana"):                           # 角色講自己的方案，程式要聽得出來
        assert rx[owners[name]].search(task.personas[name]), (week, name)
    for key, spec in task.ideas.items():                             # 「Let's go with <方案>」選得到那個方案
        assert decided_idea(f"So, let's go with {spec['en']}, because it helps.", task) == key, (week, key)
        assert find_ideas(spec["en"], task)[0] == key, (week, key)


def test_groupwork_follows_the_week(tmp_path):
    assert WORK.for_profile(None) is WORK and "make our campus cooler" in WORK.skill.body
    assert "{task_card}" not in WORK.skill.body
    wk4 = WORK.for_profile(at(tmp_path, 23))                         # 第 4 週星期二
    assert wk4.task.week == 4 and "plastic" in wk4.skill.meta["greeting"] and "single-use plastic" in wk4.skill.body
    hana = next(m for m in wk4.cast if m.name == "Hana")
    assert "discount" in hana.persona and hana.quiet
    ctx = wk4.new_context()
    assert ctx.task is TASKS[4] and ctx.week == 4
    assert "第 4 週" in wk4.snapshot(ctx)["handout"]["sections"][0]["heading"]
    wk5 = WORK.for_profile(at(tmp_path, 30))                         # 複習週：用第 1 週的卡，成績算第 5 週
    assert wk5.task is TASKS[1] and wk5.new_context().week == 5 and task_for_week(10) is TASKS[6]


def test_groupwork_objection_uses_the_card(tmp_path):
    wk6 = WORK.for_profile(at(tmp_path, 37))
    ctx = wk6.new_context()
    ctx.heard = ["Kofi", "Sofia", "Hana"]
    wk6.before_turn(ctx, "That's a good idea, but solar panels cost too much money.")
    assert ctx.weak == ["Sofia"]
    wk6.before_turn(ctx, "Let's go with solar panels.")
    assert "this semester" in ctx.script[0][1].line and not ctx.decided
    wk6.before_turn(ctx, "Let's go with Hana's stickers to remind people to turn off the lights, because it's cheap.")
    assert ctx.decided == "reminders"
    out = wk6.judge(ctx)
    assert out["items"][4]["ok"] and "這學期就有效" in out["items"][4]["label"]
    assert wk6.profile_delta(ctx, out, None)["class_week"] == 6


def test_scene_message_carries_the_weekly_board(tmp_path):
    b = CLASS.for_profile(at(tmp_path, 15)).intro()["board"]
    assert b["slide"] == "ENV 101 · Water in the City" and b["sub"].startswith("1. Too much water")
    assert len(b["title"]) == 2 and len(b["lines"]) == 4 and b["tag"]
    assert CLASS.intro()["board"]["title"] == ["Urban Heat", "Island (UHI)"]          # 第 1 週和原本的白板一樣
    assert WORK.for_profile(at(tmp_path, 44)).intro()["board"]["slide"] == "ENV 101 · Getting Around the City"
