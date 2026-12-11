"""學期模擬：戀愛玩法（模擬玩家條件到了就告白）、API 額度用完時暫停再接著跑、存檔點。不呼叫模型。"""
import asyncio
import json
import random
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from ai import llm, semester
from ai.semester import POLICIES, load_samples, model_run
from scenes.date.scene import CONFESS_AT
from engine.profile import Profile
from tests.test_semester_sim import SAMPLES


def _status_error(cls, code: int, msg: str):
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls(msg, response=httpx.Response(code, request=req), body=None)


def test_outage_classification():
    assert llm.is_outage(_status_error(anthropic.RateLimitError, 429, "rate limit"))
    assert llm.is_outage(_status_error(anthropic.BadRequestError, 400,
                                       "Your credit balance is too low to access the Anthropic API."))
    assert llm.is_outage(_status_error(anthropic.InternalServerError, 529, "Overloaded"))
    assert not llm.is_outage(_status_error(anthropic.BadRequestError, 400, "messages: field required"))
    assert not llm.is_outage(ValueError("bug"))


def test_romantic_policy_gives_the_date_hint():
    pol = POLICIES["romantic"]
    assert "date" in pol.hints and str(CONFESS_AT) in pol.hints["date"] and "第 2 次" in pol.hints["date"]
    assert not POLICIES["balanced"].hints


def test_sim_player_appends_hint():
    from ai.simulator import SimPlayer
    defn = SimpleNamespace(player_role="a student", title="Date", subtitle="Saturday",
                           intro=lambda: {"goal": "have fun"})
    plain = SimPlayer(SimpleNamespace(defn=defn), "intermediate")
    hinted = SimPlayer(SimpleNamespace(defn=defn), "intermediate", hint="Confess when ready.")
    assert hinted.system == plain.system + "\n\nYour personal plan in this scene:\nConfess when ready."


def _profile(tmp_path):
    p = Profile(tmp_path / "p.json")
    p.data["money"] = 50.0
    return p


def test_play_scene_restores_and_retries_after_outage(tmp_path):
    profile, calls, sleeps = _profile(tmp_path), [], []

    async def fake_sim(sid, level, preset, profile, hint):
        calls.append(hint)
        profile.data["money"] += 10              # 這一場有寫進玩家檔案
        if len(calls) == 1:                      # 第一次：額度用完，錯誤被場景裡面吞掉了
            llm._note_outage(_status_error(anthropic.BadRequestError, 400, "credit balance is too low"))
        return SimpleNamespace(result={"ok": True}, error="")

    probes = iter([False, True])

    async def probe():
        return next(probes)

    async def sleep(s):
        sleeps.append(s)

    run = asyncio.run(semester.play_scene("date", "intermediate", None, profile, "H", 1, fake_sim, sleep, probe))
    assert run.result == {"ok": True} and calls == ["H", "H"]
    assert profile.data["money"] == 60.0              # 第一次的 +10 還原了，只算第二次
    assert sleeps == [semester.PAUSE_FIRST, semester.PAUSE_FIRST * 2]


def test_play_scene_does_not_swallow_real_bugs(tmp_path):
    async def broken(*a, **k):
        raise ValueError("bug")
    with pytest.raises(ValueError):
        asyncio.run(semester.play_scene("cafe", "intermediate", None, _profile(tmp_path), "", 1, broken))


def test_wait_gives_up_after_max_hours():
    async def sleep(s):
        pass

    async def never():
        return False
    with pytest.raises(TimeoutError):
        asyncio.run(semester.wait_for_api("credit", 0.5, sleep, never))


def test_checkpoint_round_trip(tmp_path):
    p, rng = _profile(tmp_path), random.Random(7)
    rng.random()
    st = json.loads(json.dumps(semester._state(p, rng, 1.5, 9, {"cafe": 3}, ["cafe"], 120.0)))
    expected = rng.random()
    q, rng2 = Profile(tmp_path / "q.json"), random.Random(0)
    cost, n, played, today, used = semester._restore(st, q, rng2)
    assert (cost, n, played["cafe"], today, used) == (1.5, 9, 3, ["cafe"], 120.0)
    assert q.data["money"] == 50.0 and rng2.random() == expected


def test_romantic_samples_are_separate_and_can_confess(tmp_path):
    bal, rom = tmp_path / "balanced_intermediate.jsonl", tmp_path / "romantic_intermediate.jsonl"
    bal.write_text("\n".join(json.dumps({"scene": s, "delta": d[0]}) for s, d in SAMPLES.items()), encoding="utf-8")
    yes = {**SAMPLES["date"][0], "romance": {"partner": "Sofia", "day": 20}}
    rom.write_text(json.dumps({"scene": "date", "delta": yes}), encoding="utf-8")
    samples = load_samples([bal, rom])
    assert samples["date@romantic"] == [yes] and all("romance" not in d for d in samples["date"])
    out = model_run("romantic", samples, seed=3)
    assert out["romance"] and out["ending"] in ("romance", "perfect")
    assert not model_run("balanced", samples, seed=3)["romance"]   # 不會告白的玩法抽不到告白


def test_logs_for_level(tmp_path, monkeypatch):
    monkeypatch.setattr(semester, "LOGS", tmp_path)
    for n in ("balanced_beginner", "romantic_intermediate", "balanced_intermediate"):
        (tmp_path / f"{n}.jsonl").write_text("", encoding="utf-8")
    assert [p.stem for p in semester.logs_for("intermediate")] == ["balanced_intermediate", "romantic_intermediate"]
    assert len(semester.logs_for(None)) == 3


def test_model_confesses_only_when_eligible(tmp_path):
    yes = {**SAMPLES["date"][0], "romance": {"partner": "Sofia", "day": 20}}
    samples = {"date@romantic": [SAMPLES["date"][0], yes]}
    p = Profile(tmp_path / "p.json")
    p.data.update(day=6, relationships={"Sofia": CONFESS_AT - 5}, dates={"Sofia": 1})
    rng = random.Random(0)
    assert not any("romance" in semester.sampled_delta("date@romantic", samples, p, rng) for _ in range(20))
    p.data["relationships"]["Sofia"] = CONFESS_AT - 2      # 今天 +2 就到了 → 一定告白（不靠抽樣）
    assert all(semester.sampled_delta("date@romantic", samples, p, rng)["romance"]["partner"] == "Sofia"
               for _ in range(5))
