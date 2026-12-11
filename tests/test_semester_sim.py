"""學期模擬（ai/semester.py）：玩法怎麼挑場景、用變化量快速跑完一個學期。不呼叫模型。"""
import json
import random

from ai import semester
from ai.semester import POLICIES, load_samples, model_run, pick
from engine import calendar
from engine.profile import Profile

ENG = {"fluency": 1, "politeness": 1, "accuracy": 1}
SAMPLES = {
    "classroom": [{"energy": -15, "english": ENG, "grade": {"ENV 101": 100}, "class_week": 1}],
    "groupwork": [{"energy": -15, "english": ENG, "grade": {"ENV 101": 100}, "class_week": 1,
                   "relationships": {"Sofia": 1, "Kofi": 1, "Hana": 1}}],
    "cafe": [{"energy": -20, "money": 14, "english": ENG, "relationships": {"Jordan": 1}}],
    "party": [{"energy": -15, "english": ENG, "relationships": {"Sofia": 1, "Kofi": 1, "Hana": 1},
               "known": {"Sofia": ["home"]}}],
    "date": [{"energy": -20, "money": -8, "english": ENG, "relationships": {"Sofia": 2}, "dates": {"Sofia": 1}}],
    "loan": [{"energy": -10, "money": 40, "loan": {"owed": 40, "amount": 40}}],
    "midterm": [{"energy": -20, "english": ENG, "exam": {"ENV 101": 90}}],
    "final": [{"energy": -20, "english": ENG, "final": {"ENV 101": 90}}],
}


def at(tmp_path, day, money=100.0):
    p = Profile(tmp_path / "p.json")
    p.data["day"], p.data["money"] = day, money
    return p


def test_balanced_day_plan(tmp_path):
    rng = random.Random(0)
    mon = at(tmp_path, 8)
    assert pick(POLICIES["balanced"], mon, [], rng) == "classroom"
    assert pick(POLICIES["balanced"], mon, ["classroom"], rng) == "cafe"
    assert pick(POLICIES["balanced"], mon, ["classroom", "cafe"], rng) is None      # 沒有別的可以做
    fri = at(tmp_path, 12)
    assert pick(POLICIES["balanced"], fri, [], rng) == "party"
    assert pick(POLICIES["slacker"], fri, ["cafe"], rng) is None                    # 一天只做一件事


def test_emergency_and_exam_come_first(tmp_path):
    rng = random.Random(0)
    p = at(tmp_path, calendar.MIDTERM_DAY)
    assert pick(POLICIES["balanced"], p, ["classroom", "cafe", "party"], rng) == "midterm"
    p.trigger_event("phone", random.Random(1))
    assert pick(POLICIES["balanced"], p, [], rng) in ("phone", "midterm")


def test_loan_when_short_and_extra_shift_for_worker(tmp_path):
    rng = random.Random(0)
    p = at(tmp_path, 3, money=20.0)                      # 星期三、錢很少
    assert pick(POLICIES["worker"], p, [], rng) == "loan"
    p.apply({"money": 14}, {"scene": "cafe"})
    p.data["loan"] = {"owed": 40, "amount": 40}
    assert pick(POLICIES["worker"], p, ["cafe"], rng) == "cafe"                      # 加班
    assert pick(POLICIES["balanced"], p, ["classroom", "cafe"], rng) is None


def test_model_run_reaches_an_ending():
    out = model_run("balanced", SAMPLES, seed=3)
    assert out["ending"] and out["scenes"]["classroom"] >= 15 and out["scenes"]["cafe"] >= 40
    assert out["english"] > 0 and out["relationships"]["Sofia"] >= 8
    lazy = model_run("slacker", SAMPLES, seed=3)
    assert sum(lazy["scenes"].values()) < sum(out["scenes"].values())


def test_model_table(tmp_path, monkeypatch):
    log = tmp_path / "x.jsonl"
    log.write_text("\n".join(json.dumps({"scene": s, "delta": d[0]}) for s, d in SAMPLES.items()), encoding="utf-8")
    assert set(load_samples([log])) == set(SAMPLES)
    table, details = semester.model(4, [log])
    assert table.count("\n") == len(POLICIES) + 1 and all(len(v) == 4 for v in details.values())
