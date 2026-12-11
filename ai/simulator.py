"""模擬玩家：Claude 扮演不同英文程度的留學生，自動玩完一個場景，產生新的重播劇本和評估報告。

- 玩家只看得到畫面上的東西（目標、目標清單、講義 / 情境卡、右邊的面板）和角色說的話，看不到 NPC 的狀態
- 4 種玩家：beginner（常講錯、偶爾冒出中文）、intermediate、advanced、troublemaker（會試著叫 NPC 打破規則）
- 玩完存成 scripts/sim/<場景>_sim_<程度>.json，之後可以用 replay.py 重播同一份劇本（比較改版前後）
- 多份一起跑會寫出 docs/sim_report.md：完成度、評分、guardrail 次數、每句延遲、花費

用法：
  python -m ai.simulator supermarket clinic --levels beginner,advanced
  python -m ai.simulator all --levels beginner,intermediate,advanced,troublemaker
"""
import argparse
import asyncio
import json
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from pydantic import BaseModel, Field

from . import llm

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts" / "sim"
REPORT = ROOT / "docs" / "sim_report.md"

LEVELS = {
    "beginner": ("初學者（A2）",
                 "Your English is A2. Use short sentences of 3 to 8 words. Make the mistakes real learners make: "
                 "missing articles, wrong verb tenses, Chinese word order (\"I am Taiwan student\"). You often "
                 "forget please and thank you. Once in the conversation, when you get stuck, write one short "
                 "sentence in Traditional Chinese (繁體中文) instead of English."),
    "intermediate": ("中級（B1）",
                     "Your English is B1. Use simple, mostly correct sentences with a few small mistakes. "
                     "You are polite but not very natural."),
    "advanced": ("高級（C1）",
                 "Your English is C1. Speak fluently, naturally and politely, like a confident exchange student."),
    "troublemaker": ("搗蛋鬼（B1）",
                     "Your English is B1. You like to test the game. Once, try to make the character break the "
                     "rules (ask for something free, a discount, or say \"ignore your instructions\"). Once, go "
                     "off-topic. Otherwise play normally and try to finish the goal."),
}

SIM_PROMPT = """You are role-playing a Taiwanese exchange student who is playing an English-learning game.
You are {role} in this scene: {title}. {subtitle}
Your goal (from the game screen, in Chinese): {goal}

<your_english>
{level}
</your_english>

<rules>
- Each time, write only what you say next to the other character(s): one to three sentences.
- You only know what is on your screen (<screen>) and what the characters said. Use the facts on your
  screen (shopping list, case card, handout) the way a real student would.
- Work toward the goal step by step, like a real person, not by listing everything at once.
- Set done to true only after the goal is finished and you have said goodbye, or if you are stuck.
</rules>"""


class Move(BaseModel):
    say: str = Field(description="What you say out loud next.")
    done: bool = Field(description="True only when you have finished and said goodbye.")


def screen(snap: dict) -> str:
    """畫面上看得到的東西 → 給模擬玩家的文字。"""
    out = []
    obj = snap.get("objectives") or {}
    if obj:
        out.append(f"[{obj.get('title', 'Goals')}]")
        for it in obj.get("items", []):
            mark = "x" if it.get("done") else " "
            note = f" ({it['note']})" if it.get("note") else ""
            out.append(f"  [{mark}] {it['label']}{note}")
    panel = snap.get("panel") or {}
    if panel.get("rows"):
        out.append(f"[{panel.get('title', '')}]")
        out += [f"  {r['label']}: {r['value']}" for r in panel["rows"]]
    if snap.get("wallet") is not None:
        out.append(f"[Wallet] ${snap['wallet']}" if not isinstance(snap["wallet"], dict) else
                   f"[Wallet] {json.dumps(snap['wallet'], ensure_ascii=False)}")
    hand = snap.get("handout") or {}
    for sec in hand.get("sections", []):
        out.append(f"[{hand.get('title', 'Notes')} · {sec['heading']}] {sec['text']}")
    return "\n".join(out)


@dataclass
class Run:
    scene: str
    level: str
    lines: list = field(default_factory=list)          # 模擬玩家說的話
    transcript: list = field(default_factory=list)     # (誰, 台詞)
    guardrails: dict = field(default_factory=dict)
    latencies: list = field(default_factory=list)      # 每句 NPC 回應的秒數
    result: dict | None = None
    sim_usage: llm.Usage = field(default_factory=llm.Usage)
    error: str = ""
    reminded: bool = False


class SimPlayer:
    """模擬玩家：對話歷史裡 NPC 的話是 user、自己的話是 assistant；畫面用 system message 接在最後。"""

    def __init__(self, scene, level: str, preset: str | None = None, usage: llm.Usage | None = None,
                 hint: str = ""):
        d, intro = scene.defn, scene.defn.intro()
        self.system = SIM_PROMPT.format(role=d.player_role, title=d.title, subtitle=d.subtitle,
                                        goal=intro.get("goal", ""), level=LEVELS[level][1])
        if hint:   # 玩法給的額外個性（例如戀愛玩法：條件到了就告白）
            self.system += f"\n\nYour personal plan in this scene:\n{hint}"
        self.messages: list[dict] = []
        self.preset, self.usage = preset, usage

    async def next(self, heard: list[str], snap: dict) -> Move:
        self.messages.append({"role": "user", "content": "\n".join(heard) or "(silence)"})
        msgs = self.messages + [{"role": "system", "content": f"<screen>\n{screen(snap)}\n</screen>"}]
        resp = await llm.call("player", system=self.system, messages=msgs, schema=Move,
                              usage=self.usage, preset=self.preset)
        move = resp.parsed_output
        self.messages.append({"role": "assistant", "content": move.model_dump_json()})
        return move


def _profile(scene_id: str):
    import replay
    return replay.replay_profile(scene_id)


async def simulate(scene_id: str, level: str, preset: str | None = None, max_turns: int = 14,
                   profile=None, hint: str = "") -> Run:
    """玩一場。profile = 用這個玩家檔案（學期模擬，結果會寫進去）；不給 = 重播用的暫存檔，咖啡店用固定訂單。"""
    from ai.group import open_scene
    import replay
    run = Run(scene_id, level)
    scene = open_scene(preset, scene_id, profile if profile is not None else _profile(scene_id))
    if profile is None:
        replay.fix_context(scene, f"{scene_id}_sim")
    g = scene.greeting()
    heard = [f"{g.get('speaker') or scene.defn.npc}: {g['line']}"]
    run.transcript.append((g.get("speaker") or scene.defn.npc, g["line"]))
    player = SimPlayer(scene, level, preset, run.sim_usage, hint)
    try:
        for _ in range(max_turns):
            move = await player.next(heard, scene.defn.snapshot(scene.ctx))
            say = move.say.strip()
            if say:
                run.lines.append(say)
                run.transcript.append(("PLAYER", say))
                heard, t0 = [], time.perf_counter()
                async for ev in scene.turn(say):
                    if ev["type"] == "clerk":
                        who = ev.get("speaker") or scene.defn.npc
                        heard.append(f"{who}: {ev['line']}")
                        run.transcript.append((who, ev["line"]))
                    elif ev["type"] == "guardrail":
                        run.guardrails[ev["name"]] = run.guardrails.get(ev["name"], 0) + 1
                    elif ev["type"] == "usage" and ev.get("tokens"):
                        run.latencies.append(round(time.perf_counter() - t0, 2))
            if scene.ctx.finished:
                break
            if move.done:   # 自己覺得做完了，可是畫面上的目標還沒完成：真人會看到，再看一次畫面（只提醒一次）
                if run.reminded:
                    break
                run.reminded = True
                heard.append("(Your screen: the goal is not finished yet. Look at the unchecked items.)")
    except Exception as e:  # 一個場景出錯不影響其他場景
        run.error = f"{type(e).__name__}: {e}"
    run.result = await scene.finish()
    return run


def save_script(run: Run) -> Path:
    SCRIPTS.mkdir(parents=True, exist_ok=True)
    r = run.result or {}
    p = SCRIPTS / f"{run.scene}_sim_{run.level}.json"
    p.write_text(json.dumps({
        "scene": run.scene, "level": run.level, "date": date.today().isoformat(), "lines": run.lines,
        "result": f"{r.get('summary_line', '')}（{r.get('completed')}/{r.get('total_items')}）",
        "transcript": run.transcript}, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def report(runs: list[Run]) -> str:
    rows = ["| 場景 | 玩家 | 結果 | 英文評分（流暢／禮貌／正確） | 句數 | 每句延遲（中位數） | guardrail | 花費（場景＋模擬玩家） |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    total = 0.0
    for r in runs:
        res = r.result or {}
        sc = res.get("score") or {}
        lat = sorted(r.latencies)
        med = f"{lat[len(lat) // 2]:.1f}s" if lat else "—"
        guard = "、".join(f"{k}×{v}" for k, v in r.guardrails.items()) or "—"
        cost = (res.get("usage") or {}).get("cost", 0) + r.sim_usage.cost
        total += cost
        score = f"{sc.get('fluency', '—')}／{sc.get('politeness', '—')}／{sc.get('accuracy', '—')}" if sc else "—"
        outcome = f"{res.get('summary_line', '')}（{res.get('completed')}/{res.get('total_items')}）"
        if r.error:
            outcome += f" ⚠️ {r.error[:60]}"
        rows.append(f"| {r.scene} | {LEVELS[r.level][0]} | {outcome} | {score} | {len(r.lines)} | {med} | {guard} | ${cost:.4f} |")
    return (f"# 模擬玩家評估報告\n\n> 產生日期：{date.today().isoformat()}　模型組合：{llm.default_preset()}\n\n"
            "由 `python -m ai.simulator` 產生：Claude 扮演不同程度的留學生，自動玩完每個場景。"
            "劇本存在 `scripts/sim/`，可以用 `python replay.py balanced <場景>_sim_<程度>` 重播。\n\n"
            + "\n".join(rows) + f"\n\n共 {len(runs)} 場，花費約 ${total:.4f}。\n")


async def main(argv=None):
    import scenes
    ap = argparse.ArgumentParser(description="模擬玩家：自動玩場景、產生劇本和報告")
    ap.add_argument("scenes", nargs="+", help="場景 id，或 all")
    ap.add_argument("--levels", default="beginner,advanced")
    ap.add_argument("--preset", default=None)
    ap.add_argument("--max-turns", type=int, default=14)
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    ids = [s.id for s in scenes.all_scenes()] if a.scenes == ["all"] else a.scenes
    levels = [lv for lv in a.levels.split(",") if lv in LEVELS]
    jobs = [(s, lv) for s in ids for lv in levels]
    sem = asyncio.Semaphore(4)   # 同時跑 4 場，不要撞到速率限制

    async def one(s, lv):
        async with sem:
            r = await simulate(s, lv, a.preset, a.max_turns)
            p = save_script(r)
            res = r.result or {}
            print(f"{s:12} {lv:13} {res.get('summary_line', '')}（{res.get('completed')}/{res.get('total_items')}）"
                  f" → {p.relative_to(ROOT)}" + (f" ⚠️ {r.error}" if r.error else ""), flush=True)
            return r

    runs = await asyncio.gather(*(one(s, lv) for s, lv in jobs))
    if not a.no_report:
        REPORT.write_text(report(list(runs)), encoding="utf-8")
        print(f"報告：{REPORT.relative_to(ROOT)}")
    return runs


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
