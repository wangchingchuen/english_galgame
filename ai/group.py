"""多人場景（Multi-agent）：每個角色一個 Agent，導演決定這一句誰回。

和 ai/session.py 的 Scene 同一個介面（greeting / state / turn / finish），server 和 replay 不用知道差別。
- 導演：先用場景的規則（scenes/group.py 的 direct），判斷不了才問導演模型（結構化輸出：只能從名單選一個名字）
- 角色：沒有工具。每個角色看到的對話紀錄裡，自己的話是 assistant，其他人（包括玩家）的話是 user，前面標名字
- 回答裡如果模型順便幫別人講話（「Kofi: ...」），只留下自己的部分
"""
import asyncio
import re
from typing import AsyncIterator, Literal

from pydantic import create_model

import scenes
from engine.profile import Profile
from . import llm
from .npc import COMMON, EMOTIONS, NpcReply, is_not_english, parse_reply, to_history
from .session import Scene

HISTORY_KEEP = 60   # 每個角色看到最近幾句：雲端模型 + prompt cache，整場派對都放得下
PLAYER = "New student"

DIRECTOR = """You are the director of a group conversation in a language-learning game.
Several characters are talking with a new student. Read the last lines and decide which ONE character
should answer the student's last message: the person the student is talking to, or the person the topic
is most about. Pick ONE name from this list: {names}."""


INLINE_TAG = re.compile(r"\s*[\[(](" + "|".join(EMOTIONS) + r")[\])]\s*", re.I)


def drop_inline_tags(line: str) -> str:
    """實測：句子中間又冒出一個表情標籤（「I study marine biology. [thinking] Do you …」）。"""
    return re.sub(r"\s{2,}", " ", INLINE_TAG.sub(" ", line)).strip()


def clean_line(text: str, me: str, others: list[str]) -> str:
    """模型有時候一次寫好幾個人的台詞：只留自己的，切掉「Kofi:」「New student:」之後的部分。"""
    names = "|".join(map(re.escape, others + [PLAYER, "Student", "You", "Player"]))
    cut = re.search(rf"(?:^|\n|\s)\**({names})\**\s*:", text)
    if cut and cut.start() > 0:
        text = text[: cut.start()]
    return text.strip()


class GroupScene(Scene):
    def __init__(self, provider: str | None = None, scene: str = "party", profile: Profile | None = None):
        self.preset = provider if provider in llm.PRESETS else llm.default_preset()
        self.defn = scenes.get(scene).for_profile(profile)
        self.skill = self.defn.skill
        self.profile = profile
        self.ctx = self.defn.new_context(profile)
        self.systems = {m.name: self._member_system(m) for m in self.defn.cast}
        names = [m.name for m in self.defn.cast]
        self.director_system = DIRECTOR.format(names=", ".join(names))
        g = self.skill.meta["greeting"]
        self.log: list[tuple[str, str, str]] = [(self.defn.npc, g, "happy")]   # (誰, 台詞, 表情)
        self.ctx.last_speaker = self.defn.npc
        self.transcript: list[tuple[str, str]] = [(self.defn.npc.upper(), g)]
        self.usage = llm.Usage()
        self.player = PLAYER

    def _member_system(self, m) -> str:
        """每個角色整場不變的 system prompt（快取前綴）；每輪的狀態另外用 system message 給。"""
        others = [o.name for o in self.defn.cast if o.name != m.name]
        common = COMMON.format(player="new student", npc=m.name)
        return (f"<who_you_are>\n{m.persona}\n</who_you_are>\n{self.defn.skill.body}\n{common}\n"
                f"<others_here>{', '.join(others)} (they speak for themselves; never write their lines). "
                f"The new student is a different person, not {' or '.join(others)}.</others_here>")

    async def prewarm(self) -> None:
        """每個角色的 system prompt 都先寫進快取（同時送出）。"""
        await asyncio.gather(*(llm.prewarm("npc", system=s, usage=self.usage, preset=self.preset)
                               for s in self.systems.values()))

    def _member_state(self, name: str) -> dict:
        c = self.ctx
        asked = (f"\n{c.invited_by} just asked YOU a question. Answer {c.invited_by} in 1 short sentence."
                 if c.invited_by and c.speaking == name else "")
        return {"role": "system", "content": f"<current_state>\n{self.defn.brief_for(c, name)}{asked}\n</current_state>"}

    def _event(self, name: str, reply: NpcReply) -> dict:
        return {"type": "clerk", "line": reply.line, "emotion": reply.emotion, "speaker": name,
                "voice": self.defn.voice_of(name)}

    def _done(self, before: int | None = None) -> dict:
        """一句話的所有回應都送完了：畫面看到 usage 才讓玩家講下一句（一句話可能有好幾個人回）。"""
        return self._usage_event(self.usage.tokens if before is None else before)

    def greeting(self) -> dict:
        return self._event(self.defn.npc, NpcReply(line=self.skill.meta["greeting"],
                                                   emotion=self.skill.meta.get("greeting_emotion", "happy")))

    def _said(self, name: str, reply: NpcReply) -> dict:
        self.log.append((name, reply.line, reply.emotion))
        self.transcript.append((name.upper(), reply.line))
        self.ctx.last_speaker = name
        return self._event(name, reply)

    def history_for(self, name: str) -> list[dict]:
        """這個角色看到的對話：自己的話是 assistant，別人的話是 user（連續的 user 會合併成一則）。
        一定以 user 開始、以 user 結束（後面才能接 system message）。"""
        items = [{"role": "user", "content": "(The conversation starts.)"}]
        for who, line, emo in self.log[-HISTORY_KEEP:]:
            if who == name:
                items.append({"role": "assistant", "content": to_history(NpcReply(line=line, emotion=emo))})
            else:
                items.append({"role": "user", "content": f"{who}: {line}"})
        if items[-1]["role"] == "assistant":
            items.append({"role": "user", "content": "(Everyone is listening.)"})
        return items

    async def _choose(self, text: str) -> tuple[list[str], dict | None]:
        """規則決定誰說話；規則判斷不了才問導演 Agent。回傳 (名單, 給畫面的紀錄)。"""
        rule = self.defn.direct(self.ctx, text)
        if rule:
            return rule, {"type": "tool", "name": "director", "args": {"by": "rule"}, "result": ", ".join(rule)}
        choices = self.defn.director_choices(self.ctx)
        lines = "\n".join(f"{who}: {line}" for who, line, _ in self.log[-6:])
        Pick = create_model("Pick", name=(Literal[tuple(choices)], ...))
        try:
            resp = await llm.call("director", system=self.director_system, schema=Pick, usage=self.usage,
                                  preset=self.preset, messages=[{"role": "user", "content":
                                  f"{lines}\n\nWho answers? One name from: {', '.join(choices)}."}])
            said = resp.parsed_output.name
        except Exception as e:  # 導演失敗不影響對話
            said = f"error: {type(e).__name__}"
        pick = next((n for n in choices if re.search(rf"\b{re.escape(n)}\b", said, re.I)), None)
        name = pick or self.defn.fallback_speaker(self.ctx)
        return [name], {"type": "tool", "name": "director", "args": {"by": "agent" if pick else "fallback"},
                        "result": f"{name}（導演模型：{said.strip()[:40]}）"}

    async def turn(self, text: str) -> AsyncIterator[dict]:
        self.transcript.append(("PLAYER", text))
        self.log.append((PLAYER, text, "neutral"))
        self.ctx.player_text = text
        yield {"type": "thinking"}
        if is_not_english(text):  # 和一對一場景一樣：不呼叫模型，剛剛說話的人用固定台詞回
            yield {"type": "guardrail", "name": "language", "detail": "非英文輸入，程式直接回覆，沒有呼叫模型"}
            yield self._said(self.ctx.last_speaker or self.defn.npc,
                             NpcReply(line=self.skill.meta["language_refusal"], emotion="confused"))
            yield self._done()
            return
        self.defn.before_turn(self.ctx, text)
        fixed = self.defn.scripted_lines(self.ctx)
        if fixed is not None:
            for name, reply in fixed:
                self.ctx.speaking = name
                yield self._said(name, reply)
            yield self.state()
            yield self._done()
            if self.ctx.finished:
                yield {"type": "scene_over"}
            return

        speakers, trace = await self._choose(text)
        if trace:
            yield trace
        before = self.usage.tokens
        for i, name in enumerate(speakers):
            self.ctx.speaking = name
            if i > 0:  # 第二個人：前一個人已經回了，提醒他不要重複
                self.ctx.second = True
            others = [m.name for m in self.defn.cast if m.name != name]
            reply = None
            for _ in range(2):
                try:
                    resp = await llm.call("npc", system=self.systems[name], usage=self.usage, preset=self.preset,
                                          messages=self.history_for(name) + [self._member_state(name)])
                except Exception as e:
                    yield {"type": "guardrail", "name": "model_error", "detail": f"{name}: {type(e).__name__}"}
                    continue
                reply = parse_reply(clean_line(llm.text_of(resp), name, others), name)
                reply.line = drop_inline_tags(reply.line)
                if reply.line and reply.line != "...":
                    break
            self.ctx.second = False
            self.ctx.invited_by = ""
            if reply is None:
                if i == 0:
                    self.transcript.pop()
                    self.log.pop()
                    raise RuntimeError(f"{name} 沒有回覆，這句沒有送出，請再試一次。")
                break
            self.defn.after_line(self.ctx, name, reply.line)
            yield self._said(name, reply)
            yield self.state()
            # 角色問了害羞的人一個問題（「Hana, what do you think?」）：輪到那個人回答
            quiet = [m.name for m in self.defn.cast if m.quiet and m.name not in speakers and "?" in reply.line
                     and m.name not in self.ctx.invited and re.search(rf"\b{re.escape(m.name)}\b", reply.line)]
            if quiet and len(speakers) <= self.defn.max_speakers:
                speakers.append(quiet[0])
                self.ctx.invited.add(quiet[0])
                self.ctx.invited_by = name
                yield {"type": "tool", "name": "director", "args": {"by": "invite"}, "result": f"{name} → {quiet[0]}"}
        yield self._done(before)
        if self.ctx.finished:
            yield {"type": "scene_over"}


def open_scene(provider: str | None, scene_id: str, profile: Profile | None = None) -> Scene:
    """server / replay 用：多人場景用 GroupScene，其他用一對一的 Scene。"""
    defn = scenes.get(scene_id)
    cls = GroupScene if getattr(defn, "cast", None) else Scene
    return cls(provider, scene_id, profile)
