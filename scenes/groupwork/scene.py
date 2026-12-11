"""上課的小組討論：ENV 101 分組，Kofi、Sofia、Hana 和玩家要從任務卡選「一個」方案。每週一張任務卡（tasks.py）。

- 多人場景（scenes/group.py + ai/group.py），導演決定誰回話；Hana 很害羞，要叫她的名字她才會說
- 每個人有自己的方案和弱點（只寫在他自己的 <who_you_are>）。任務卡：預算少、要很快有效
  → Kofi 的方案太慢、Sofia 的方案太貴，Hana 的方案才符合（玩家不問 Hana 就不會知道）
- 玩家說「Let's go with …」= 提出決定。程式判斷：
  還有人沒說過意見 → 有人用固定台詞說「等等，還沒聽 Hana 的」；方案不符合任務卡 → 有人指出問題（只說一次，
  玩家堅持就照玩家的）；不然小組同意，場景結束
- 角色有沒有說出自己的方案，用他的台詞裡有沒有方案的關鍵字判斷（after_line）
- 成績算進 ENV 101 的課堂成績（那一週）
"""
import copy
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from ai.skills import SceneSkill
from engine import calendar
from engine.profile import english_delta
from scenes.classroom.scene import COURSE
from scenes.group import GroupContext, GroupSceneDef, Member
from scenes.groupwork.tasks import TASKS, Task, task_for_week

WEEK1 = TASKS[1]
IDEAS = WEEK1.ideas   # 第 1 週（測試和沒有玩家檔案時）
_RX: dict = {}


def idea_re(task: Task) -> dict:
    if task.week not in _RX:
        _RX[task.week] = {k: re.compile(v["rx"], re.I) for k, v in task.ideas.items()}
    return _RX[task.week]


BASE = {  # 角色本身的個性（每週一樣），方案和弱點來自任務卡
    "Kofi": ("kofi", "am_adam", True, "You are Kofi, a friendly and funny classmate.", False),
    "Sofia": ("sofia", "bf_isabella", False, "You are Sofia, an organized and talkative classmate who studies "
                                             "architecture.", False),
    "Hana": ("hana", "af_nicole", False, "You are Hana, a kind but very shy classmate. You speak quietly in short "
                                         "sentences.", True),
}


def cast_for(task: Task) -> list[Member]:
    out = []
    for name, (pid, voice, male, who, quiet) in BASE.items():
        persona = f"{who}\n{task.personas[name]}"
        if quiet:
            persona += "\nYou only share your idea when someone asks YOU."
        out.append(Member(pid, name, voice, male, persona, quiet=quiet))
    return out


CAST = cast_for(WEEK1)

OPINION = re.compile(r"\b(i think|i believe|in my opinion|i'd (like to )?suggest|i suggest|how about|what about|"
                     r"what if|maybe we (could|can|should)|we (could|should|can)|my idea|i (like|prefer|agree with))\b",
                     re.I)
DISAGREE = re.compile(r"\b(i see (your|what you)|(that's|it's) a (good|great|nice|interesting) (idea|point),? but|"
                      r"good (idea|point),? but|i agree,? but|i'?m not (so )?sure|i don'?t (really )?think|"
                      r"the problem is|i'?m worried|maybe not|but (it|they|trees?|green roofs?) (is|are|takes?|"
                      r"costs?|might|would|will|need))\b", re.I)
REASON = re.compile(r"\b(because|since|so (that|it|we)|it'?s (cheap|fast|quick)|that way)\b", re.I)
DECIDE = re.compile(r"\b(let'?s (go with|choose|pick|do|vote for|use|try)|we('ll| will| should) (go with|choose|pick)|"
                    r"so we (agree|choose|pick|decide|decided)|our (idea|choice|decision|group'?s idea) (is|will be)|"
                    r"(i think )?we should (go with|choose|pick)|we decided?|i vote for|shall we (go with|choose))\b",
                    re.I)
COST = re.compile(r"\b(expensive|cost|costs|money|budget|cheap|price)\b", re.I)
TIME = re.compile(r"\b(years?|months?|long time|takes? (too )?long|slow|grow|summer|time|next (week|month))\b", re.I)


def find_ideas(text: str, task: Task = WEEK1) -> list[str]:
    """這句話提到的方案（照出現位置）。「plants on the roof」是綠屋頂，不是種樹。"""
    hits = []
    for k, rx in idea_re(task).items():
        m = rx.search(text)
        if m:
            hits.append((m.start(), k))
    return [k for _, k in sorted(hits)]


def decided_idea(text: str, task: Task = WEEK1) -> str | None:
    """「Let's go with …」後面第一個方案；沒有就是這句話裡的第一個。"""
    m = DECIDE.search(text)
    if not m:
        return None
    after = find_ideas(text[m.start():], task)
    return (after or find_ideas(text, task) or [None])[0]


@dataclass
class GroupworkContext(GroupContext):
    task: Task = WEEK1
    week: int = 1                                   # 第幾週（複習週用之前的任務卡，成績算這一週）
    shared: bool = False
    my_idea: str = ""
    heard: list = field(default_factory=list)       # 說過自己方案的人（照順序）
    disagreed: bool = False
    reasons: set = field(default_factory=set)       # 玩家說過理由的方案
    objected: set = field(default_factory=set)      # 已經有人反對過的方案
    decided: str = ""
    decision_reason: bool = False
    script: list = field(default_factory=list)      # 這一句由程式說的台詞
    weak: list = field(default_factory=list)        # 這一句玩家提到了誰的弱點
    asked: list = field(default_factory=list)       # 這一句玩家問了誰

    @property
    def finished(self) -> bool:
        return bool(self.decided)


class Groupwork(GroupSceneDef):
    id = "groupwork"
    icon = "🗣️"
    energy_cost = 15
    player_role = "the new student"
    cast = CAST
    task = WEEK1
    week = 1

    def for_profile(self, profile) -> "Groupwork":
        """依週數換任務卡：角色的方案、開場白、system prompt 裡的任務卡。"""
        week = calendar.week(profile.data["day"]) if profile is not None else 1
        task = task_for_week(week)
        week = max(1, min(calendar.WEEKS, week))
        return self if week == self.week else with_task(self, task, week)

    def card(self, profile) -> dict:
        return GroupSceneDef.card(self.for_profile(profile), profile)

    def intro(self) -> dict:
        from scenes.classroom.units import board
        return {**super().intro(), "board": board(self.week)}

    def new_context(self, profile=None) -> GroupworkContext:
        return GroupworkContext(task=self.task, week=self.week)

    def director_choices(self, ctx):
        return ["Kofi", "Sofia"]

    # ---------- 玩家的話 ----------
    def before_turn(self, ctx: GroupworkContext, text: str) -> None:
        ctx.script = []
        ideas, task = find_ideas(text, ctx.task), ctx.task
        if ideas and OPINION.search(text) and not DECIDE.search(text):
            ctx.shared = True
            ctx.my_idea = ctx.my_idea or ideas[0]
        if DISAGREE.search(text):
            ctx.disagreed = True
        if REASON.search(text):
            ctx.reasons |= set(ideas)
        ctx.weak = [task.ideas[i]["owner"] for i in ideas if task.ideas[i]["con"]
                    and ((task.ideas[i]["owner"] == "Sofia" and COST.search(text))
                         or (task.ideas[i]["owner"] == "Kofi" and TIME.search(text)))]
        ctx.asked = [m.name for m in self.cast if re.search(rf"\b{m.name}\b", text, re.I)]
        idea = decided_idea(text, task)
        if idea:
            self._decide(ctx, idea, bool(REASON.search(text)) or idea in ctx.reasons)

    def _decide(self, ctx: GroupworkContext, idea: str, reason: bool) -> None:
        missing = [m.name for m in self.cast if m.name not in ctx.heard]
        spec = ctx.task.ideas[idea]
        if missing:
            who = next((n for n in ("Sofia", "Kofi") if n not in missing), "Kofi")
            names = " and ".join(missing)
            ctx.script = [(who, NpcReply(line=f"Wait, before we decide... we haven't heard {names}'s idea yet. "
                                              f"{missing[0]}, what do you think?", emotion="thinking"))]
            return
        if not spec["fits"] and idea not in ctx.objected:
            ctx.objected.add(idea)
            who = "Sofia" if spec["owner"] != "Sofia" else "Kofi"
            ctx.script = [(who, NpcReply(line=f"Hmm, I'm not sure. {spec['con'][0].upper()}{spec['con'][1:]}, and the "
                                              f"card says {ctx.task.limits}.", emotion="thinking"))]
            return
        ctx.decided = idea
        ctx.decision_reason = reason
        lines = []
        if spec["owner"] == "Hana":
            lines.append(("Hana", NpcReply(line="Really? My idea? Thank you... I'm glad you asked me.", emotion="happy")))
        elif not spec["fits"]:
            lines.append(("Hana", NpcReply(line="Um... okay. If everyone agrees.", emotion="neutral")))
        lines.append(("Sofia", NpcReply(line=f"Okay! So our group's idea is {spec['en']}. I'll write it on the card.",
                                        emotion="happy")))
        lines.append(("Kofi", NpcReply(line="Nice teamwork, everyone! Professor Grant, we're ready!", emotion="happy")))
        ctx.script = lines

    def scripted_lines(self, ctx: GroupworkContext):
        return ctx.script or None

    def after_line(self, ctx: GroupworkContext, name: str, line: str) -> None:
        mine = next(k for k, v in ctx.task.ideas.items() if v["owner"] == name)
        if name not in ctx.heard and idea_re(ctx.task)[mine].search(line):
            ctx.heard.append(name)

    # ---------- 每個人看到的狀態 ----------
    def brief_for(self, ctx: GroupworkContext, name: str) -> str:
        heard = ", ".join(ctx.heard) or "nobody yet"
        lines = ["You don't know the new student's name. Talk to them as 'you'; never call them Hana, Kofi or Sofia.",
                 f"People who already shared their idea: {heard}."]
        if ctx.shared:
            lines.append(f"The new student's idea: {ctx.task.ideas[ctx.my_idea]['en']}.")
        if name in ctx.weak:
            lines.append("The new student just talked about the weak point of YOUR idea. Admit it honestly and "
                         "politely in 1 or 2 sentences.")
        elif name not in ctx.heard:
            lines.append("If the new student asks what you think, share your idea and your reason in 1 or 2 sentences.")
        else:
            lines.append("React to what the new student just said in 1 or 2 short sentences.")
        if ctx.second:
            lines.append("Someone already answered before you. Give only YOUR own short answer; do not repeat them.")
        if name == "Hana":
            lines.append("Someone asked you directly. Speak quietly; you can start with 'Um, maybe...'.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def handout(self, task: Task = WEEK1) -> dict:
        return {"title": "任務卡和討論的句子 Task card", "button": "任務卡 Task", "icon": "🗂️", "sections": [
            {"heading": f"任務卡 Task card（第 {task.week} 週）", "text": task.card},
            {"heading": "說出想法", "text": "I think we should … because … · How about …? · In my opinion, …"},
            {"heading": "問別人", "text": "What do you think, Kofi? · Hana, what's your idea? · Does everyone agree?"},
            {"heading": "有禮貌地不同意", "text": "That's a good idea, but … · I see your point, but I'm worried that … · "
                                           f"{task.disagree}"},
            {"heading": "做決定", "text": "So, let's go with … because … · Our group's idea is …"},
        ]}

    def snapshot(self, ctx: GroupworkContext) -> dict:
        items = [
            {"label": "說出你的想法 Share your idea", "done": ctx.shared, "active": not ctx.shared,
             "note": ctx.task.ideas[ctx.my_idea]["zh"] if ctx.my_idea else ""},
            {"label": "聽每個人的意見 Hear everyone", "done": len(ctx.heard) == len(self.cast),
             "active": len(ctx.heard) < len(self.cast), "note": f"{len(ctx.heard)}/{len(self.cast)}"},
            {"label": "有禮貌地不同意 Disagree politely", "done": ctx.disagreed, "active": not ctx.disagreed, "note": ""},
            {"label": "做出決定 Make a decision", "done": bool(ctx.decided), "active": not ctx.decided,
             "note": ctx.task.ideas[ctx.decided]["zh"] if ctx.decided else ""},
        ]
        rows = [{"label": m.name, "value": next(v["zh"] for v in ctx.task.ideas.values() if v["owner"] == m.name)
                 if m.name in ctx.heard else "？"} for m in self.cast]
        if ctx.my_idea:
            rows.append({"label": "你 You", "value": ctx.task.ideas[ctx.my_idea]["zh"]})
        return {"objectives": {"title": "小組討論 Group work", "items": items}, "wallet": None,
                "panel": {"title": "大家的方案 Ideas", "empty": "", "total": None, "rows": rows},
                "handout": self.handout(ctx.task), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: GroupworkContext) -> dict:
        spec = ctx.task.ideas.get(ctx.decided)
        items = [
            {"label": "說出自己的想法", "ok": ctx.shared, "note": ctx.task.ideas[ctx.my_idea]["zh"] if ctx.my_idea else ""},
            {"label": "聽完每個人的意見", "ok": len(ctx.heard) == len(self.cast), "note": "、".join(ctx.heard) or "沒有"},
            {"label": "有禮貌地不同意", "ok": ctx.disagreed, "note": ""},
            {"label": "做出小組決定", "ok": bool(ctx.decided), "note": spec["zh"] if spec else "沒有決定"},
            {"label": f"符合任務卡（{ctx.task.limits_zh}）", "ok": bool(spec and spec["fits"]),
             "note": "" if not spec or spec["fits"] else spec["con"]},
            {"label": "說出理由", "ok": ctx.decision_reason, "note": ""},
        ]
        done = sum(i["ok"] for i in items)
        grade = round(done / len(items) * 100)
        notes = []
        if "Hana" not in ctx.heard:
            notes.append("🤫 Hana 一直沒機會說。她的方案其實最符合任務卡，下次問問她：「Hana, what do you think?」")
        return {"items": items, "completed": done, "total_items": len(items), "grade": grade,
                "summary_line": f"小組討論成績 {grade}%", "notes": notes}

    def profile_delta(self, ctx: GroupworkContext, outcome, score) -> dict:
        return {"energy": -self.energy_cost, "english": english_delta(score),
                "vocab_new": (score or {}).get("vocab", []), "grade": {COURSE: outcome["grade"]},
                "class_week": ctx.week,
                "relationships": {n: 1 for n in ctx.heard}}


TASK_CARD = "Task card: {card} The group must give one reason."


def with_task(scene: "Groupwork", task: Task, week: int | None = None) -> "Groupwork":
    d = copy.copy(scene)
    d.task, d.cast = task, cast_for(task)
    d.week = week or task.week
    d.subtitle = f"上課 · 小組討論 · 第 {d.week} 週" + ("（複習）" if d.week != task.week else "")
    meta = {**scene.skill.meta, "greeting": task.greeting}
    d.skill = SceneSkill(scene.skill.name, meta, BODY.replace("{task_card}", TASK_CARD.format(card=task.card)))
    return d


_scene = Groupwork()
BODY = _scene.skill.body
SCENE = with_task(_scene, WEEK1, 1)
