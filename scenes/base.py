"""場景定義的共同介面。

一個場景 = 一份 SKILL.md（人設、規則、固定台詞）+ 一個 SceneDef 子類別（工具、狀態、判定、對玩家檔案的影響）。
劇情骨架和規則在程式裡，NPC 的對話交給 LLM；NPC 只能透過工具改變狀態。
新增場景：在 scenes/ 底下開一個資料夾，放 SKILL.md 和 scene.py，再加進 scenes/__init__.py 的 REGISTRY。
"""
import re

from ai.skills import SceneSkill, load
from engine import calendar
from engine.context import SceneContext


class SceneDef:
    id: str = ""
    icon: str = "📍"
    energy_cost: int = 10
    player_role: str = "the student"       # NPC 怎麼稱呼玩家（給 guardrail 的提示用）
    claims: dict[str, re.Pattern] = {}     # 工具名稱 → 「說了就代表做了」的句型
    readonly_tools: tuple[str, ...] = ()   # 場景結束後還能用的工具
    emergency: bool = False                # 突發事件：只有事件發生時才出現在選單上，結束後不能重玩
    once: bool = False                     # 只能玩一次（考試）

    @property
    def replayable(self) -> bool:
        return not (self.emergency or self.once)

    def __init__(self):
        self.skill: SceneSkill = load(self.id)
        m = self.skill.meta
        self.title, self.subtitle, self.npc = m["title"], m.get("subtitle", ""), m["npc"]
        self.voice, self.voice_speed = m.get("voice"), float(m.get("voice_speed", 1.0))

    def for_profile(self, profile) -> "SceneDef":
        """開場時依玩家檔案決定這一場的設定（例如約會對象）。一般場景不用改，回傳自己。"""
        return self

    def memory_targets(self, ctx) -> list[str]:
        """場景結束時，哪些角色會記住玩家說的自己的事（長期記憶，ai/memory.py）。"""
        return []

    # ---------- 給選單和畫面 ----------
    def card(self, profile) -> dict:
        ok, reason = self.available(profile)
        return {"id": self.id, "title": self.title, "subtitle": self.subtitle, "npc": self.npc,
                "icon": self.icon, "energy_cost": self.energy_cost, "available": ok, "reason": reason,
                "emergency": self.emergency, "days": calendar.days_label(self.id)}

    def visible(self, profile) -> bool:
        """突發事件的場景只在事件發生時出現。"""
        if not self.emergency:
            return True
        ev = profile.data.get("event") if profile is not None else None
        return bool(ev) and ev["kind"] == self.id

    def available(self, profile) -> tuple[bool, str]:
        if not self.visible(profile):
            return False, "現在沒有需要處理的事"
        if profile is not None and profile.data.get("ending"):
            return False, "學期結束了"
        if profile is not None and not calendar.on_schedule(self.id, profile.data["day"]):
            today = calendar.WEEKDAYS[calendar.weekday(profile.data["day"])]
            return False, f"課表：今天{today}沒有"
        if not profile.can_afford(self.energy_cost):
            return False, "體力不夠，先結束今天休息"
        return True, ""

    def intro(self) -> dict:
        m = self.skill.meta
        return {"type": "scene", "id": self.id, "title": self.title, "subtitle": self.subtitle,
                "npc": self.npc, "goal": m.get("goal", ""), "end_label": m.get("end_label", "離開 End scene"),
                "male": m.get("male", "false").lower() == "true", "end_icon": m.get("end_icon", "🚪"),
                "done_text": m.get("done_text", "目標完成！All done.")}

    # ---------- 給 Agent ----------
    def persona(self) -> str:
        raise NotImplementedError

    def tools(self) -> list:
        raise NotImplementedError

    def logic(self) -> dict:
        """工具名稱 → 純邏輯 (ctx, args) -> str。工具呼叫被寫成文字時，程式用這個代為執行。"""
        raise NotImplementedError

    def new_context(self, profile) -> SceneContext:
        raise NotImplementedError

    def brief(self, ctx) -> str:
        """每一輪注入 instructions 的狀態摘要（dynamic instructions）。"""
        return ""

    def before_turn(self, ctx, text: str) -> None:
        """玩家每講一句、呼叫模型之前，程式先處理（例如考試：記下答案、換下一段）。"""

    def after_reply(self, ctx, line: str) -> None:
        """NPC 說完一句之後（例如：他真的說了那件事，才算玩家知道）。"""

    def scripted_reply(self, ctx):
        """這一句由程式直接回（ai.npc.NpcReply），不呼叫模型；None = 交給 NPC。"""
        return None

    async def grade_with(self, preset, ctx, transcript, usage=None) -> dict | None:
        """場景自己的評分（例如考試的獨立評分模型，ai/llm.py 的 exam）。回傳和評分 Agent 一樣格式的分數；None = 用一般的評分 Agent。"""
        return None

    def closing_line(self) -> str:
        return self.skill.meta.get("closing", "Thank you. See you next time!")

    # ---------- 狀態與結果 ----------
    def snapshot(self, ctx) -> dict:
        raise NotImplementedError

    def judge(self, ctx) -> dict:
        raise NotImplementedError

    def profile_delta(self, ctx, outcome: dict, score: dict | None) -> dict:
        return {"energy": -self.energy_cost}

    def eval_focus(self) -> str:
        return self.skill.meta.get("eval_focus", "everyday spoken English")


TOOL_BUDGET = 10  # 一輪（玩家講一句）最多幾次工具呼叫；超市一次買四樣東西約 8 次


def _turn_limit(ctx: SceneContext) -> str | None:
    """實測：qwen2.5 一次平行呼叫全部工具、把每種藥都試一遍，而且每一步都重來，直到請求逾時。
    超過次數就不執行，直接叫它回話。（不擋「重複一樣的呼叫」：中間記了過敏之後再開一次藥是正常的。）"""
    if len(ctx.tool_log) - ctx.turn_start >= TOOL_BUDGET:
        return "Too many tool calls this turn. Do NOT call any more tools. Reply to the person now."
    return None


def run_tool(ctx: SceneContext, scene: SceneDef, name: str, args: dict) -> str:
    """所有工具都走這裡：上鎖、場景結束後擋掉會改狀態的工具、留下紀錄。"""
    with ctx.lock:
        if ctx.finished and name not in scene.readonly_tools:
            r = ("This part is already finished, nothing to do. Do NOT call any more tools. "
                 "Just say goodbye.")
        else:
            r = _turn_limit(ctx) or scene.logic()[name](ctx, args)
        ctx.tool_log.append((name, args, r))
    return r
