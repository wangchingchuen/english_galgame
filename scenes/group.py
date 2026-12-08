"""多人場景的共同介面（派對、小組討論）：好幾個角色同時在場，每個角色是一個獨立的 Agent。

- 誰說話由「導演」決定：先用規則（玩家叫了誰的名字、對大家問問題、回應剛剛說話的人），
  規則判斷不了才問導演 Agent（ai/group.py），導演的回答也要是名單裡的人，不然用規則的預設
- 每個角色只看到自己的 <current_state>（brief_for），裡面只有他自己知道的事
- 和一對一的場景一樣沒有工具：狀態由程式從玩家的話判斷，角色說完話以後 after_line 再檢查他是不是真的講了
"""
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from engine.context import SceneContext
from scenes.base import SceneDef


@dataclass
class GroupContext(SceneContext):
    last_speaker: str = ""   # 上一個說話的角色（玩家說「你呢？」就是問他）
    speaking: str = ""       # 現在輪到誰（brief_for 用）
    second: bool = False     # 這一句已經有人先回了（第二個人不要重複）
    invited_by: str = ""     # 別的角色剛剛點名問了這個人（害羞的人被問才會開口）
    invited: set = field(default_factory=set)  # 被別的角色點名過的害羞的人（一場只一次，免得一直重複同一句）


@dataclass
class Member:
    id: str          # 立繪（web/art.js 的 PEOPLE）
    name: str
    voice: str
    male: bool
    persona: str     # 這個角色的人設（英文，給他自己的 Agent）
    quiet: bool = False  # 害羞：沒被叫到名字就不太說話，導演也不會自己派他


GROUP = re.compile(r"\b(you guys|you all|y'?all|everyone|everybody|all of you|both of you|guys|"
                   r"what about you two|what do you (all|both) think)\b", re.I)
QUESTION = re.compile(r"\?|^\s*(what|where|who|why|how|when|which|do|does|did|are|is|can|could|would|have|has)\b", re.I)
YOU = re.compile(r"\b(you|your|yours)\b", re.I)


def named(text: str, cast: list[Member]) -> list[str]:
    """玩家講到的名字（照出現順序）。"""
    hits = []
    for m in cast:
        for mt in re.finditer(rf"\b{re.escape(m.name)}\b", text, re.I):
            hits.append((mt.start(), m.name))
    return list(dict.fromkeys(n for _, n in sorted(hits)))


def is_question(text: str) -> bool:
    return bool(QUESTION.search(text))


def done_today(profile, scene_id: str) -> bool:
    if profile is None:
        return False
    day = profile.data["day"]
    return any(h.get("day") == day and h.get("scene") == scene_id for h in profile.data.get("history", []))


class GroupSceneDef(SceneDef):
    cast: list[Member] = []
    max_speakers = 2      # 一句話最多幾個人回（CPU 上每個人都要多等一次模型）

    def member(self, name: str) -> Member:
        return next(m for m in self.cast if m.name == name)

    def intro(self) -> dict:
        return {**super().intro(), "cast": [{"id": m.id, "name": m.name, "male": m.male} for m in self.cast]}

    def voice_of(self, name: str) -> str | None:
        return next((m.voice for m in self.cast if m.name == name), self.voice)

    # 一對一場景用的介面，多人場景不用
    def tools(self):
        return []

    def logic(self):
        return {}

    def persona(self) -> str:
        return self.skill.body

    # ---------- 導演 ----------
    def direct(self, ctx, text: str) -> list[str] | None:
        """這一句誰回、照順序。None = 規則判斷不了，交給導演 Agent。"""
        names = named(text, self.cast)
        if names:
            return names[: self.max_speakers]
        if GROUP.search(text):  # 問大家：話多的人先回，害羞的人不會主動
            talkers = [m.name for m in self.cast if not m.quiet]
            last = ctx.last_speaker if ctx.last_speaker in talkers else None
            order = ([n for n in talkers if n != last] + ([last] if last else []))
            return order[: self.max_speakers]
        if ctx.last_speaker and YOU.search(text) and is_question(text):  # 「你呢？」= 剛剛說話的人
            return [ctx.last_speaker]
        return None

    def fallback_speaker(self, ctx) -> str:
        """導演 Agent 沒給出名單上的人時：剛剛說話的人，不然第一個不害羞的人。"""
        if ctx.last_speaker:
            return ctx.last_speaker
        return next(m.name for m in self.cast if not m.quiet)

    def director_choices(self, ctx) -> list[str]:
        """導演 Agent 可以選的人（害羞的人不會被派去接沒叫他的話）。"""
        return [m.name for m in self.cast if not m.quiet]

    # ---------- 每個角色 ----------
    def brief_for(self, ctx, name: str) -> str:
        return ""

    def after_line(self, ctx, name: str, line: str) -> None:
        """角色說完一句話：檢查他講了什麼（例如真的說出自己的家鄉才算玩家知道了）。"""

    def scripted_lines(self, ctx) -> list[tuple[str, NpcReply]] | None:
        """程式直接說的台詞（誰, 台詞）；None = 交給導演和角色。"""
        return None
