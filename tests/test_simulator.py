"""模擬玩家（ai/simulator.py）：只看得到畫面、存成可以重播的劇本、報告。用假的 Claude。"""
import asyncio
import json

import replay
from ai import llm, simulator
from fake_claude import who


def test_screen_shows_only_what_the_player_sees():
    from ai.group import open_scene
    s = open_scene(None, "clinic")
    text = simulator.screen(s.defn.snapshot(s.ctx))
    assert "ibuprofen" in text and "[ ]" in text                 # 情境卡和目標清單
    assert "Patient chart" not in text and "<current_state>" not in text


def test_simulate_saves_a_replayable_script(claude, tmp_path, monkeypatch):
    monkeypatch.setattr(simulator, "SCRIPTS", tmp_path)
    moves = iter([{"say": "Hi! Where is the milk?", "done": False},
                  {"say": "Thanks, bye!", "done": True},
                  {"say": "", "done": True}])                      # 目標沒完成：提醒一次，還是說做完了 → 停

    def handler(kw):
        if who(kw) == "player":
            return next(moves)
        if who(kw) == "eval":
            return {"fluency": 1, "politeness": 1, "accuracy": 1, "vocab": ["aisle"], "tips": [], "summary": "好"}
        return "[happy] Aisle 3!"
    claude.handler = handler
    run = asyncio.run(simulator.simulate("supermarket", "beginner"))
    assert run.lines == ["Hi! Where is the milk?", "Thanks, bye!"] and not run.error
    assert run.transcript[0][0] == "Maya" and ("PLAYER", "Thanks, bye!") in run.transcript
    player = [c for c in claude.calls if who(c) == "player"]
    assert player[0]["model"] == llm.SONNET
    seen = player[0]["messages"][-1]
    assert seen["role"] == "system" and "milk" in seen["content"] and "HIDDEN" not in seen["content"]
    assert "A2" in str(player[0]["system"])                      # 程度寫在 system 裡
    assert run.reminded and "not finished" in player[2]["messages"][-2]["content"]
    path = simulator.save_script(run)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["lines"] == run.lines and path.name == "supermarket_sim_beginner.json"
    md = simulator.report([run])
    assert "| supermarket | 初學者（A2） |" in md and "1／1／1" in md


def test_replay_loads_sim_scripts_and_date_profile():
    assert replay.load_script("supermarket")[0].startswith("Hi")
    assert replay.replay_profile("date_sim_beginner").data["relationships"]["Sofia"] == 18
    assert replay.replay_profile("supermarket_sim_beginner") is None
