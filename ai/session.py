"""一場場景：把玩家的一句話變成一串事件（工具呼叫、guardrail、NPC 台詞、狀態）。

哪個場景都走同一套流程，場景之間的差別都在 SceneDef（scenes/）。
終端機版（main.py）和網頁版（server.py）共用這裡，只是顯示方式不同。

送給 Claude 的請求長這樣（前面固定、後面只會往後加 → 整段都能從 prompt cache 讀）：
  tools（整場不變）→ system（場景規則）→ 歷史 → 玩家這句 → system message（這一輪的 <current_state>）
"""
import asyncio
from typing import AsyncIterator

import scenes
from engine.profile import Profile
from . import llm, memory
from .evaluator import evaluate
from .npc import (NpcReply, find_tool_text, is_not_english, parse_reply, state_message, system_prompt, to_history,
                  unbacked_claims)

MAX_STEPS = 8  # 一句話裡最多幾次模型請求（工具迴圈）

NUDGE_TOOL = ("In your previous attempt you wrote a tool call as plain text, so it did NOT run. "
              "Use the real tool-calling interface, then answer {player}.")
NUDGE_CLAIM = ("In your previous attempt you told {player} you did something, but you did NOT call {tools}. "
               "Nothing changed in the game. Call {tools} now with the right arguments, "
               "then tell {player} what really happened.")
NUDGE_SURE = "If you are not sure what {player} wants, ask them to confirm instead of saying you did it."
NUDGE_EMPTY = "Your previous attempt had no spoken reply. Reply now: [emotion] then what you say."
NUDGE_STOP = "Stop calling tools. What really happened is in <current_state>. Answer {player} now."


def opening(scene) -> list[dict]:
    """對話一定要從 user 開始：用一句固定的旁白開場，再接 NPC 的招呼（固定 → 也在快取前綴裡）。"""
    g = scene.skill.meta["greeting"]
    return [{"role": "user", "content": f"({scene.player_role.capitalize()} arrives.)"},
            {"role": "assistant", "content": to_history(NpcReply(line=g, emotion="happy"))}]


class Scene:
    def __init__(self, provider: str | None = None, scene: str = "supermarket", profile: Profile | None = None):
        self.preset = provider if provider in llm.PRESETS else llm.default_preset()
        self.defn = scenes.get(scene).for_profile(profile)
        self.skill = self.defn.skill
        self.profile = profile
        self.ctx = self.defn.new_context(profile)
        self.tools = {t.name: t for t in self.defn.tools()}
        self.tool_specs = [t.spec() for t in self.tools.values()]
        self.system = system_prompt(self.defn)
        self.history: list = opening(self.defn)
        self.transcript: list[tuple[str, str]] = [("NPC", self.skill.meta["greeting"])]
        self.usage = llm.Usage()
        self.player = self.defn.player_role

    @property
    def label(self) -> str:
        return llm.LABELS[self.preset]

    def greeting(self) -> dict:
        return {"type": "clerk", "line": self.skill.meta["greeting"], "speaker": self.defn.npc,
                "emotion": self.skill.meta.get("greeting_emotion", "happy")}

    async def prewarm(self) -> None:
        """NPC 打招呼的同時，在背景把這一場的固定前綴（工具 + 場景規則）寫進 prompt cache。"""
        await llm.prewarm("npc", system=self.system, tools=self.tool_specs or None, usage=self.usage,
                          preset=self.preset)

    def state(self) -> dict:
        return {"type": "state", **self.defn.snapshot(self.ctx)}

    def _say(self, reply: NpcReply) -> dict:
        self.transcript.append(("NPC", reply.line))
        self.defn.after_reply(self.ctx, reply.line)
        return {"type": "clerk", "line": reply.line, "emotion": reply.emotion, "speaker": self.defn.npc}

    def _usage_event(self, before: int) -> dict:
        v = self.usage.view()
        return {"type": "usage", "tokens": self.usage.tokens - before, "total": v["tokens"],
                "cost": v["cost"], "cache_hit": v["cache_hit"]}

    def _fixed(self, base: list, reply: NpcReply) -> list[dict]:
        """程式決定的台詞（不呼叫模型）：照樣寫進歷史，之後的請求前綴不變。"""
        self.history = base + [{"role": "assistant", "content": to_history(reply)}]
        return [self._say(reply), self.state()]

    async def turn(self, text: str) -> AsyncIterator[dict]:
        self.transcript.append(("PLAYER", text))
        base = self.history + [{"role": "user", "content": text}]
        self.ctx.turn_start = len(self.ctx.tool_log)
        self.ctx.player_text = text
        self.defn.before_turn(self.ctx, text)
        yield {"type": "thinking"}
        if (fixed := self.defn.scripted_reply(self.ctx)) is not None:  # 程式決定的固定台詞，不呼叫模型
            for ev in self._fixed(base, fixed):
                yield ev
            if self.ctx.finished:
                yield {"type": "scene_over"}
            return
        if is_not_english(text):  # Guardrail 1：非英文 → 固定台詞，完全不呼叫模型（0 token）
            yield {"type": "guardrail", "name": "language", "detail": "非英文輸入，程式直接回覆，沒有呼叫模型"}
            for ev in self._fixed(base, NpcReply(line=self.skill.meta["language_refusal"], emotion="confused")):
                yield ev
            return

        before = self.usage.tokens
        notes: list[str] = []
        names = list(self.tools)
        for attempt in range(4):
            msgs = base + [state_message(self.defn, self.ctx, "\n".join(notes))]
            said, stuck = "", True
            for _ in range(MAX_STEPS):
                resp = await llm.call("npc", system=self.system, messages=msgs, tools=self.tool_specs or None,
                                      usage=self.usage, preset=self.preset)
                msgs.append({"role": "assistant", "content": resp.content})
                uses = [b for b in resp.content if b.type == "tool_use"]
                if resp.stop_reason != "tool_use" or not uses:
                    said, stuck = llm.text_of(resp), False
                    break
                results = []
                for b in uses:
                    r, err = self._run(b.name, b.input)
                    yield {"type": "tool", "name": b.name, "args": b.input, "result": r}
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": r, "is_error": err})
                yield self.state()
                msgs.append({"role": "user", "content": results})

            if stuck:  # 一直呼叫工具停不下來
                yield {"type": "guardrail", "name": "max_turns", "detail": f"一句話呼叫模型超過 {MAX_STEPS} 次，程式接手"}
                if self.ctx.finished:  # 目標已經完成：用固定台詞收尾
                    for ev in self._fixed(base, NpcReply(line=self.defn.closing_line(), emotion="happy")):
                        yield ev
                    yield self._usage_event(before)
                    yield {"type": "scene_over"}
                    return
                notes = [NUDGE_STOP.format(player=self.player)]
                continue

            # Guardrail 2：工具呼叫被寫成文字
            if calls := find_tool_text(said, names):
                shown = ", ".join(n for n, _ in calls)
                if attempt == 0:
                    yield {"type": "guardrail", "name": "tool_text_retry", "detail": f"回答裡出現工具文字（{shown}），要求重送"}
                    notes = [NUDGE_TOOL.format(player=self.player)]
                    continue
                yield {"type": "guardrail", "name": "tool_text_fallback", "detail": f"程式代為執行：{shown}"}
                done = []
                for name, args in calls:
                    r = scenes.run_tool(self.ctx, self.defn, name, args)
                    done.append(f"{name}({args}) -> {r}")
                    yield {"type": "tool", "name": name, "args": args, "result": r}
                yield self.state()
                notes = ["The game system already ran these tools for you:\n" + "\n".join(done)
                         + f"\nDo not call them again. Now answer {self.player}."]
                continue

            # Guardrail 3：說了「幫你加進購物籃」「下一題」卻沒呼叫工具
            if missing := unbacked_claims(self.ctx, said, self.defn.claims):
                tools = ", ".join(missing)
                yield {"type": "guardrail", "name": "claim_without_tool",
                       "detail": f"{self.defn.npc} 說要做 {tools} 但沒呼叫工具，退回重做"}
                notes = [NUDGE_CLAIM.format(player=self.player, tools=tools)]
                if attempt >= 1:
                    notes.append(NUDGE_SURE.format(player=self.player))
                continue

            reply = parse_reply(said, self.defn.npc)
            if reply.line == "...":
                yield {"type": "guardrail", "name": "empty_reply", "detail": "模型沒有說話，要求重送"}
                notes = [NUDGE_EMPTY]
                continue

            self.history = msgs  # 成功的這一次整段保留（只往後加，下一輪的前綴才會命中快取）
            yield self._say(reply)
            yield self._usage_event(before)
            yield self.state()
            if self.ctx.finished:
                yield {"type": "scene_over"}
            return

        self.transcript.pop()
        raise RuntimeError(f"{self.defn.npc} 連續幾次都沒有正確回覆，這句沒有送出，請換個說法再試一次。")

    def _run(self, name: str, args: dict) -> tuple[str, bool]:
        t = self.tools.get(name)
        if t is None:
            return f"There is no tool called {name}.", True
        return t(self.ctx, args)

    async def _grade(self) -> tuple[dict, dict | None]:
        """考試先用自己的評分（沒作答時回傳 None）；其他場景用一般的評分。"""
        score = await self.defn.grade_with(self.preset, self.ctx, self.transcript, self.usage)
        outcome = self.defn.judge(self.ctx)   # 考試評分會寫入各部分的分數，所以判定放在後面
        if score is None:
            try:
                score = await evaluate(self.transcript, outcome, scene=self.defn.title, focus=self.defn.eval_focus(),
                                       npc=self.defn.npc, usage=self.usage, preset=self.preset)
            except Exception as e:  # 評分失敗不影響結果畫面
                print(f"[evaluator] {type(e).__name__}: {e}")
        return outcome, score

    async def finish(self) -> dict:
        """場景結果由程式判定；英文表現交給評分；兩者換算成玩家檔案的變化量。
        評分和記憶擷取彼此獨立 → 同時送出。"""
        (outcome, score), memories = await asyncio.gather(self._grade(), self._remember())
        result = {"type": "result", "scene": self.defn.id, "title": self.defn.title, "extra": [],
                  "money_left": None, "notes": [], **outcome, "score": score,
                  "replayable": self.defn.replayable, "usage": self.usage.view()}
        if memories:
            result["memories"] = memories
            for name, facts in memories.items():
                result["notes"] = result["notes"] + [f"🧠 {name} 記住了：" + "、".join(
                    f[len("The student "):].rstrip(".") for f in facts)]
        if self.profile is not None:
            delta = self.defn.profile_delta(self.ctx, outcome, score)
            if memories:
                delta["memories"] = memories
            result["profile_delta"] = self.profile.apply(delta, {
                "scene": self.defn.id, "title": self.defn.title,
                "completed": outcome["completed"], "total": outcome["total_items"]})
            result["profile"] = self.profile.view()
        return result

    async def _remember(self) -> dict:
        """長期記憶：角色記住玩家這一場說的自己的事（記憶模型抽出 + 程式驗證）。"""
        targets = self.defn.memory_targets(self.ctx)
        if not targets or self.profile is None:
            return {}
        said = [t for who, t in self.transcript if who == "PLAYER"]
        known = self.profile.data.get("memories", {})
        try:
            facts = await memory.extract(said, sum((known.get(n, []) for n in targets), []),
                                         usage=self.usage, preset=self.preset)
        except Exception as e:
            print(f"[memory] {type(e).__name__}: {e}")
            return {}
        return {n: facts for n in targets} if facts else {}
