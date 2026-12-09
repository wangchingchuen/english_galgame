"""一場場景：把玩家的一句話變成一串事件（工具呼叫、guardrail、NPC 台詞、狀態）。

哪個場景都走同一套流程，場景之間的差別都在 SceneDef（scenes/）。
終端機版（main.py）和網頁版（server.py）共用這裡，只是顯示方式不同。
"""
import asyncio
import os
import json
from typing import AsyncIterator

from openai import RateLimitError
from agents import Runner
from agents.exceptions import (InputGuardrailTripwireTriggered, MaxTurnsExceeded, ModelBehaviorError,
                               OutputGuardrailTripwireTriggered)

import scenes
from engine.profile import Profile
from scenes.base import TOOL_BUDGET
from . import models
from .evaluator import evaluate
from . import memory
from .npc import NpcReply, build_agent, find_tool_text, parse_reply, to_history

NUDGE_TOOL = ("SYSTEM NOTE: Your last reply wrote a tool call as plain text, so it did NOT run. "
              "Use the real tool-calling interface, then answer {player}.")
NUDGE_CLAIM = ("SYSTEM NOTE: You told {player} you did something, but you did NOT call {tools}. "
               "Nothing changed in the game. Call {tools} now with the right arguments, "
               "then tell {player} what really happened.")
NUDGE_JSON = "SYSTEM NOTE: Your last reply was not valid. Reply again: [emotion] then what you say."


class Scene:
    def __init__(self, provider: str | None = None, scene: str = "supermarket", profile: Profile | None = None):
        self.provider = models.get(provider)
        self.defn = scenes.get(scene).for_profile(profile)
        self.skill = self.defn.skill
        self.profile = profile
        self.ctx = self.defn.new_context(profile)
        self.agent = build_agent(self.defn, self.provider.build())
        self.talker = self.agent.clone(tools=[], output_guardrails=[])  # 工具叫太多次時，只回話用
        g = self.skill.meta["greeting"]
        self.history: list = [{"role": "assistant", "content": to_history(NpcReply(line=g, emotion="happy"))}]
        self.transcript: list[tuple[str, str]] = [("NPC", g)]
        self.total_tokens = 0
        self.player = self.defn.player_role

    def greeting(self) -> dict:
        return {"type": "clerk", "line": self.skill.meta["greeting"], "speaker": self.defn.npc,
                "emotion": self.skill.meta.get("greeting_emotion", "happy")}

    def state(self) -> dict:
        return {"type": "state", **self.defn.snapshot(self.ctx)}

    def _say(self, reply: NpcReply) -> dict:
        self.transcript.append(("NPC", reply.line))
        self.defn.after_reply(self.ctx, reply.line)
        return {"type": "clerk", "line": reply.line, "emotion": reply.emotion, "speaker": self.defn.npc}

    async def turn(self, text: str) -> AsyncIterator[dict]:
        self.transcript.append(("PLAYER", text))
        base = self.history + [{"role": "user", "content": text}]
        extra: list = []  # 重試時補給模型的系統提示 / 程式代為執行的工具結果
        self.ctx.turn_start = len(self.ctx.tool_log)
        self.ctx.player_text = text
        self.defn.before_turn(self.ctx, text)
        yield {"type": "thinking"}
        if (fixed := self.defn.scripted_reply(self.ctx)) is not None:  # 程式決定的固定台詞，不呼叫模型
            self.history = base + [{"role": "assistant", "content": to_history(fixed)}]
            yield self._say(fixed)
            yield self.state()
            if self.ctx.finished:
                yield {"type": "scene_over"}
            return

        for attempt in range(4):
            pending: dict[str, dict] = {}  # call_id → 工具呼叫（平行呼叫時用 id 配對結果）
            over_budget = False
            try:
                result = Runner.run_streamed(self.agent, base + extra, context=self.ctx, max_turns=8)
                async for ev in result.stream_events():
                    if len(self.ctx.tool_log) - self.ctx.turn_start > TOOL_BUDGET and not over_budget:
                        over_budget = True  # 實測：回「不要再呼叫」它也不聽，一輪叫了 300 次 → 直接中斷
                        result.cancel()
                        continue
                    if ev.type != "run_item_stream_event":
                        continue
                    if ev.name == "tool_called":
                        raw = ev.item.raw_item
                        try:
                            args = json.loads(getattr(raw, "arguments", "") or "{}")
                        except json.JSONDecodeError:
                            args = {"raw": getattr(raw, "arguments", "")}
                        pending[getattr(raw, "call_id", "")] = {"type": "tool", "name": getattr(raw, "name", "?"), "args": args}
                    elif ev.name == "tool_output":
                        raw = ev.item.raw_item
                        cid = raw.get("call_id", "") if isinstance(raw, dict) else getattr(raw, "call_id", "")
                        call = pending.pop(cid, {"type": "tool", "name": "?", "args": {}})
                        yield {**call, "result": str(ev.item.output)}
                        yield self.state()
                if over_budget:
                    async for ev in self._reply_without_tools(base, extra):
                        yield ev
                    return
                reply = parse_reply(str(result.final_output), self.defn.npc)
            except InputGuardrailTripwireTriggered:
                line = self.skill.meta["language_refusal"]
                yield {"type": "guardrail", "name": "language", "detail": "非英文輸入，程式直接回覆，沒有呼叫模型"}
                self.history = base + [{"role": "assistant", "content": to_history(NpcReply(line=line, emotion="confused"))}]
                yield self._say(NpcReply(line=line, emotion="confused"))
                return
            except OutputGuardrailTripwireTriggered as e:
                info = e.guardrail_result.output.output_info
                if "missing" in info:  # 說了「幫你加進購物籃」「下一題」卻沒呼叫工具
                    said = _final_text(e)
                    tools = ", ".join(info["missing"])
                    yield {"type": "guardrail", "name": "claim_without_tool",
                           "detail": f"{self.defn.npc} 說要做 {tools} 但沒呼叫工具，退回重做"}
                    extra.append({"role": "assistant", "content": said})
                    extra.append({"role": "system", "content": NUDGE_CLAIM.format(player=self.player, tools=tools)})
                    if attempt >= 2:  # 重做兩次還是不行：讓店員不要宣稱做了
                        extra.append({"role": "system", "content": "If you are not sure, ask the customer to confirm instead."})
                    continue
                async for ev in self._recover(info["calls"], attempt, extra):
                    yield ev
                continue
            except ModelBehaviorError as e:  # 小模型常把工具 JSON 直接當回答，結構化輸出解析失敗
                calls = find_tool_text(_raw_text(e), list(self.defn.logic()))
                if calls:
                    async for ev in self._recover(calls, attempt, extra):
                        yield ev
                else:
                    yield {"type": "guardrail", "name": "bad_json", "detail": str(e)[:200]}
                    extra.append({"role": "system", "content": NUDGE_JSON})
                continue
            except MaxTurnsExceeded:  # 模型一直呼叫工具停不下來
                yield {"type": "guardrail", "name": "max_turns", "detail": "工具呼叫超過 8 次，程式接手"}
                if self.ctx.finished:  # 目標已經完成：用固定台詞收尾
                    reply = NpcReply(line=self.defn.closing_line(), emotion="happy")
                    self.history = base + [{"role": "assistant", "content": to_history(reply)}]
                    yield self._say(reply)
                    yield self.state()
                    yield {"type": "scene_over"}
                    return
                extra.append({"role": "system", "content": "SYSTEM NOTE: Stop calling tools. Answer the customer now."})
                continue
            except RateLimitError:
                yield {"type": "guardrail", "name": "rate_limit", "detail": "超過每分鐘請求上限，20 秒後重試"}
                await asyncio.sleep(20)
                continue

            self.history = result.to_input_list()
            used = result.context_wrapper.usage.total_tokens
            self.total_tokens += used
            yield self._say(reply)
            yield {"type": "usage", "tokens": used, "total": self.total_tokens}
            yield self.state()
            if self.ctx.finished:
                yield {"type": "scene_over"}
            return

        self.transcript.pop()
        raise RuntimeError(f"{self.defn.npc} 連續幾次都沒有正確回覆，這句沒有送出，請換個說法再試一次。")

    async def _reply_without_tools(self, base: list, extra: list) -> AsyncIterator[dict]:
        """工具叫太多次：中斷那次執行，改用沒有工具的同一個角色只回話。
        已經執行的工具結果都在 <current_state> 裡；那一大串工具紀錄不放進歷史，免得後面的回合跟著壞掉。"""
        yield {"type": "guardrail", "name": "tool_budget",
               "detail": f"這句話已經呼叫超過 {TOOL_BUDGET} 次工具，程式中斷，改成只回話"}
        note = {"role": "system", "content": f"SYSTEM NOTE: The game stopped your tool calls. What really happened is in "
                f"<current_state>. Do not call or mention tools. Answer {self.player} now in one to three sentences."}
        result = await Runner.run(self.talker, base + extra + [note], context=self.ctx, max_turns=1)
        reply = parse_reply(str(result.final_output), self.defn.npc)
        self.history = base + [{"role": "assistant", "content": to_history(reply)}]
        used = result.context_wrapper.usage.total_tokens
        self.total_tokens += used
        yield self._say(reply)
        yield {"type": "usage", "tokens": used, "total": self.total_tokens}
        yield self.state()
        if self.ctx.finished:
            yield {"type": "scene_over"}

    async def _recover(self, calls, attempt: int, extra: list) -> AsyncIterator[dict]:
        """前兩次要求模型重送；之後由程式代為執行它想呼叫的工具，再請它根據結果回答。"""
        names = ", ".join(n for n, _ in calls)
        if attempt < 1:
            yield {"type": "guardrail", "name": "tool_text_retry", "detail": f"回答裡出現工具文字（{names}），要求重送"}
            extra.append({"role": "system", "content": NUDGE_TOOL.format(player=self.player)})
            return
        yield {"type": "guardrail", "name": "tool_text_fallback", "detail": f"程式代為執行：{names}"}
        results = []
        for name, args in calls:
            r = scenes.run_tool(self.ctx, self.defn, name, args)
            results.append(f"{name}({args}) -> {r}")
            yield {"type": "tool", "name": name, "args": args, "result": r}
        yield self.state()
        extra.append({"role": "system", "content": "SYSTEM NOTE: The game system already ran these tools for you:\n"
                      + "\n".join(results) + f"\nDo not call them again. Now answer {self.player}."})

    async def finish(self) -> dict:
        """場景結果由程式判定；英文表現交給評分 Agent；兩者換算成玩家檔案的變化量。"""
        evaluator = models.get(os.getenv("EVAL_PROVIDER", "cloud"))
        score = await self.defn.grade_with(evaluator, self.ctx, self.transcript)  # 考試：獨立的考試評分
        outcome = self.defn.judge(self.ctx)
        jobs = [self._remember(evaluator)]
        if score is None:
            jobs.append(evaluate(evaluator.build(), self.transcript, outcome,
                                 scene=self.defn.title, focus=self.defn.eval_focus(), npc=self.defn.npc))
        done = await asyncio.gather(*jobs, return_exceptions=True)
        memories = done[0] if isinstance(done[0], dict) else {}
        if len(done) > 1:
            score = done[1] if isinstance(done[1], dict) else None
            if isinstance(done[1], Exception):  # 評分失敗不影響結果畫面
                print(f"[evaluator] {type(done[1]).__name__}: {done[1]}")
        result = {"type": "result", "scene": self.defn.id, "title": self.defn.title, "extra": [],
                  "money_left": None, "notes": [], **outcome, "score": score,
                  "replayable": self.defn.replayable}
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

    async def _remember(self, evaluator) -> dict:
        """長期記憶：角色記住玩家這一場說的自己的事（記憶 Agent 抽出 + 程式驗證）。"""
        targets = self.defn.memory_targets(self.ctx)
        if not targets or self.profile is None:
            return {}
        said = [t for who, t in self.transcript if who == "PLAYER"]
        known = self.profile.data.get("memories", {})
        try:
            facts = await memory.extract(evaluator.build(), said, sum((known.get(n, []) for n in targets), []))
        except Exception as e:
            print(f"[memory] {type(e).__name__}: {e}")
            return {}
        return {n: facts for n in targets} if facts else {}


def _final_text(e: OutputGuardrailTripwireTriggered) -> str:
    return str(e.guardrail_result.agent_output or "")


def _raw_text(e: Exception) -> str:
    """從 ModelBehaviorError 盡量撈出模型原始回答。"""
    parts = [str(e)]
    data = getattr(e, "run_data", None)
    for resp in getattr(data, "raw_responses", []) or []:
        for item in getattr(resp, "output", []) or []:
            for c in getattr(item, "content", []) or []:
                parts.append(getattr(c, "text", "") or "")
    return "\n".join(parts)
