"""上課的小組討論：ENV 101 分組，Kofi、Sofia、Hana 和玩家要選「一個」讓校園變涼的方案。

- 多人場景（scenes/group.py + ai/group.py），導演決定誰回話；Hana 很害羞，要叫她的名字她才會說
- 每個人有自己的方案和弱點（只寫在他自己的 <current_state>）。任務卡：預算少、明年夏天前要有效
  → Kofi 的種樹太慢、Sofia 的綠屋頂太貴，Hana 的淺色屋頂才符合（玩家不問 Hana 就不會知道）
- 玩家說「Let's go with …」= 提出決定。程式判斷：
  還有人沒說過意見 → 有人用固定台詞說「等等，還沒聽 Hana 的」；方案不符合任務卡 → 有人指出問題（只說一次，
  玩家堅持就照玩家的）；不然小組同意，場景結束
- 角色有沒有說出自己的方案，用他的台詞裡有沒有方案的關鍵字判斷（after_line）
- 成績算進 ENV 101 的課堂成績
"""
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from engine.profile import english_delta
from scenes.classroom.scene import COURSE
from scenes.group import GroupContext, GroupSceneDef, Member

# 方案 → 英文、中文、是誰的、符不符合任務卡、弱點、關鍵字（照判斷順序：先抓「綠屋頂」，再抓「樹」）
IDEAS = {
    "green_roof": {"en": "a green roof on the library", "zh": "圖書館綠屋頂", "owner": "Sofia", "fits": False,
                   "con": "green roofs are really expensive, much more than our budget",
                   "rx": r"\bgreen roofs?\b|\broof ?gardens?\b|\bgardens? on (the )?roofs?\b|\bplants? on (the )?roofs?\b"},
    "cool_roof": {"en": "painting the roofs and the parking lot a light color", "zh": "屋頂和停車場漆成淺色",
                  "owner": "Hana", "fits": True, "con": "",
                  "rx": r"\b(white|light|cool|reflective|bright)\b[\w\s-]{0,20}?\b(roofs?|paint|pavements?|parking|"
                        r"surfaces?|colou?rs?)\b|\bpaint\w*\b[\w\s]{0,25}?\b(white|light|roofs?|parking)\b|\bcool roofs?\b"},
    "trees": {"en": "planting more trees", "zh": "種更多樹", "owner": "Kofi", "fits": False,
              "con": "trees take years to grow, so they won't give much shade by next summer",
              "rx": r"\btrees?\b"},
    "shade": {"en": "shade sails over the walkways", "zh": "走道加遮陽棚", "owner": None, "fits": True, "con": "",
              "rx": r"\bshade (sails?|structures?|tents?|cloth)\b|\bumbrellas?\b|\bawnings?\b|\bsunshades?\b"},
}
IDEA_RE = {k: re.compile(v["rx"], re.I) for k, v in IDEAS.items()}

CAST = [
    Member("kofi", "Kofi", "am_adam", True,
           "You are Kofi, a friendly and funny classmate.\nYour idea: plant more trees around the campus, because "
           "trees give shade and cool the air.\nWeak point (admit it if someone mentions time): trees take years "
           "to grow."),
    Member("sofia", "Sofia", "bf_isabella", False,
           "You are Sofia, an organized and talkative classmate who studies architecture.\nYour idea: build a "
           "green roof on the library, because plants keep the building cool and hold rainwater.\nWeak point "
           "(admit it if someone mentions money or cost): green roofs are expensive."),
    Member("hana", "Hana", "af_nicole", False,
           "You are Hana, a kind but very shy classmate. You speak quietly in short sentences.\nYour idea: paint "
           "the roofs and the parking lot a light color, because light colors reflect sunlight. It is cheap and "
           "it works right away.\nYou only share your idea when someone asks YOU.", quiet=True),
]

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
TIME = re.compile(r"\b(years?|long time|slow|grow|summer|time)\b", re.I)


def find_ideas(text: str) -> list[str]:
    """這句話提到的方案（照出現位置）。「plants on the roof」是綠屋頂，不是種樹。"""
    hits = []
    for k, rx in IDEA_RE.items():
        m = rx.search(text)
        if m:
            hits.append((m.start(), k))
    return [k for _, k in sorted(hits)]


def decided_idea(text: str) -> str | None:
    """「Let's go with …」後面第一個方案；沒有就是這句話裡的第一個。"""
    m = DECIDE.search(text)
    if not m:
        return None
    after = find_ideas(text[m.start():])
    return (after or find_ideas(text) or [None])[0]


@dataclass
class GroupworkContext(GroupContext):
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

    def new_context(self, profile=None) -> GroupworkContext:
        return GroupworkContext()

    def director_choices(self, ctx):
        return ["Kofi", "Sofia"]

    # ---------- 玩家的話 ----------
    def before_turn(self, ctx: GroupworkContext, text: str) -> None:
        ctx.script = []
        ideas = find_ideas(text)
        if ideas and OPINION.search(text) and not DECIDE.search(text):
            ctx.shared = True
            ctx.my_idea = ctx.my_idea or ideas[0]
        if DISAGREE.search(text):
            ctx.disagreed = True
        if REASON.search(text):
            ctx.reasons |= set(ideas)
        ctx.weak = [IDEAS[i]["owner"] for i in ideas if IDEAS[i]["owner"] and IDEAS[i]["con"]
                    and ((i == "green_roof" and COST.search(text)) or (i == "trees" and TIME.search(text)))]
        ctx.asked = [m.name for m in self.cast if re.search(rf"\b{m.name}\b", text, re.I)]
        idea = decided_idea(text)
        if idea:
            self._decide(ctx, idea, bool(REASON.search(text)) or idea in ctx.reasons)

    def _decide(self, ctx: GroupworkContext, idea: str, reason: bool) -> None:
        missing = [m.name for m in self.cast if m.name not in ctx.heard]
        spec = IDEAS[idea]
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
                                              "card says the budget is small and it has to help by next summer.",
                                         emotion="thinking"))]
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
        mine = next(k for k, v in IDEAS.items() if v["owner"] == name)
        if name not in ctx.heard and IDEA_RE[mine].search(line):
            ctx.heard.append(name)

    # ---------- 每個人看到的狀態 ----------
    def brief_for(self, ctx: GroupworkContext, name: str) -> str:
        heard = ", ".join(ctx.heard) or "nobody yet"
        lines = ["You don't know the new student's name. Talk to them as 'you'; never call them Hana, Kofi or Sofia.",
                 f"People who already shared their idea: {heard}."]
        if ctx.shared:
            lines.append(f"The new student's idea: {IDEAS[ctx.my_idea]['en']}.")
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
    def handout(self) -> dict:
        return {"title": "任務卡和討論的句子 Task card", "button": "任務卡 Task", "icon": "🗂️", "sections": [
            {"heading": "任務卡 Task card", "text": "Choose ONE idea to make our campus cooler. The budget is small, "
                                                 "and it must help by next summer. Give one reason."},
            {"heading": "說出想法", "text": "I think we should … because … · How about …? · In my opinion, …"},
            {"heading": "問別人", "text": "What do you think, Kofi? · Hana, what's your idea? · Does everyone agree?"},
            {"heading": "有禮貌地不同意", "text": "That's a good idea, but … · I see your point, but I'm worried that … · "
                                           "I'm not sure. Trees take years to grow."},
            {"heading": "做決定", "text": "So, let's go with … because … · Our group's idea is …"},
        ]}

    def snapshot(self, ctx: GroupworkContext) -> dict:
        items = [
            {"label": "說出你的想法 Share your idea", "done": ctx.shared, "active": not ctx.shared,
             "note": IDEAS[ctx.my_idea]["zh"] if ctx.my_idea else ""},
            {"label": "聽每個人的意見 Hear everyone", "done": len(ctx.heard) == len(self.cast),
             "active": len(ctx.heard) < len(self.cast), "note": f"{len(ctx.heard)}/{len(self.cast)}"},
            {"label": "有禮貌地不同意 Disagree politely", "done": ctx.disagreed, "active": not ctx.disagreed, "note": ""},
            {"label": "做出決定 Make a decision", "done": bool(ctx.decided), "active": not ctx.decided,
             "note": IDEAS[ctx.decided]["zh"] if ctx.decided else ""},
        ]
        rows = [{"label": m.name, "value": next(v["zh"] for v in IDEAS.values() if v["owner"] == m.name)
                 if m.name in ctx.heard else "？"} for m in self.cast]
        if ctx.my_idea:
            rows.append({"label": "你 You", "value": IDEAS[ctx.my_idea]["zh"]})
        return {"objectives": {"title": "小組討論 Group work", "items": items}, "wallet": None,
                "panel": {"title": "大家的方案 Ideas", "empty": "", "total": None, "rows": rows},
                "handout": self.handout(), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: GroupworkContext) -> dict:
        spec = IDEAS.get(ctx.decided)
        items = [
            {"label": "說出自己的想法", "ok": ctx.shared, "note": IDEAS[ctx.my_idea]["zh"] if ctx.my_idea else ""},
            {"label": "聽完每個人的意見", "ok": len(ctx.heard) == len(self.cast), "note": "、".join(ctx.heard) or "沒有"},
            {"label": "有禮貌地不同意", "ok": ctx.disagreed, "note": ""},
            {"label": "做出小組決定", "ok": bool(ctx.decided), "note": spec["zh"] if spec else "沒有決定"},
            {"label": "符合任務卡（便宜、明年夏天前有效）", "ok": bool(spec and spec["fits"]),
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
                "relationships": {n: 1 for n in ctx.heard}}


SCENE = Groupwork()
