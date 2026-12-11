"""上課場景：Professor Grant 依講義問 3 個問題。

- 題目由程式出：開場就打開第 1 題，寫進教授每輪看到的狀態；一題結束，record_answer 的結果直接附上下一題。
  （第一版讓教授自己呼叫 ask_question 拿題目，7B 模型直接自己編題目，整堂課卡住，所以改成程式出題）
- 作答次數、提示次數、什麼時候換下一題，都由程式決定（ClassContext）
- 答得對不對由教授（LLM）依照講義的重點判斷，因為要看意思而不是字面；但最多兩次機會、不能跳題，由程式控管
- 講義是唯一的知識來源：教授回答學生的問題前要用 lookup_handout 查
"""
import copy
import re
from dataclasses import dataclass, field
from typing import Literal

from ai.npc import RunContextWrapper

from ai.npc import tool
from engine.context import SceneContext
from engine.profile import english_delta
from ai.skills import SceneSkill
from engine import calendar
from scenes.base import SceneDef, run_tool
from scenes.classroom.units import LAST_WEEK, UNITS, Unit, board, unit_for_week

COURSE = "ENV 101"
MAX_ATTEMPTS = 2
VERDICT_POINTS = {"correct": 1.0, "partial": 0.5, "incorrect": 0.0}
VERDICT_LABEL = {"correct": "✅ correct", "partial": "🟡 partial", "incorrect": "❌ incorrect"}

# 第 1 週（重播劇本、測試和沒有玩家檔案時用）
WEEK1 = UNITS[1]
QUESTIONS = WEEK1.questions
HANDOUT_TITLE, HANDOUT = WEEK1.handout_title, WEEK1.sections


@dataclass
class ClassContext(SceneContext):
    unit: Unit = WEEK1               # 這週的單元（講義和題目）
    current: int = 0                 # 目前開放作答的題目 index；等於題數時代表全部結束
    attempts: list = field(default_factory=lambda: [0] * 3)
    verdicts: list = field(default_factory=lambda: [None] * 3)
    hints: int = 0

    @property
    def questions(self) -> list:
        return self.unit.questions

    @property
    def finished(self) -> bool:
        return self.current >= len(self.questions)


# ---------- 純邏輯 ----------
def question_brief(i: int, unit: Unit = WEEK1) -> str:
    q = unit.questions[i]
    return (f"Q{i + 1} of {len(unit.questions)}: \"{q.text}\"\n"
            f"Key points (for you only, never read them out): {q.key_points}")


def record_answer_logic(ctx: ClassContext, verdict: str, note: str = "") -> str:
    if ctx.finished:
        return "All questions are already done."
    if verdict not in VERDICT_POINTS:
        return "Rejected: verdict must be correct, partial or incorrect."
    i = ctx.current
    ctx.attempts[i] += 1
    ctx.verdicts[i] = verdict
    n = i + 1
    if verdict == "correct" or ctx.attempts[i] >= MAX_ATTEMPTS:
        ctx.current += 1
        if ctx.finished:
            nxt = "That was the last question. Give short feedback, thank the student and end the class."
        else:
            # 只給下一題的題目，不給評分重點：實測模型拿到重點就先把下一題的答案講出來了
            nxt = (f"In the SAME reply, after the feedback, ask the next question in your own words: "
                   f"\"{ctx.questions[ctx.current].text}\" Do NOT explain or hint at its answer.")
        return f"Q{n} closed as {verdict}. Give one or two sentences of feedback on THIS answer only. {nxt}"
    left = MAX_ATTEMPTS - ctx.attempts[i]
    return (f"Recorded Q{n} attempt {ctx.attempts[i]} as {verdict}. The question stays open "
            f"({left} more try). Say what was good, and ask for the missing part. Do not give the answer yet.")


def give_hint_logic(ctx: ClassContext) -> str:
    if ctx.finished:
        return "No question is open, so there is nothing to hint."
    ctx.hints += 1
    return f"Hint for Q{ctx.current + 1} (say it in your own words): {ctx.questions[ctx.current].hint}"


def lookup_handout_logic(query: str, unit: Unit = WEEK1) -> str:
    words = {w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2}
    scored = []
    for s in unit.sections:
        text = f"{s['heading']} {s['text']}".lower()
        scored.append((sum(text.count(w) for w in words), s))
    best = max(scored, key=lambda x: x[0])
    if best[0] == 0:
        return f"'{query}' is not in today's handout. Tell the student it is not part of today's class."
    s = best[1]
    return f"From the handout, section \"{s['heading']}\": {s['text']}"


LOGIC = {
    "record_answer": lambda ctx, a: record_answer_logic(ctx, str(a.get("verdict", "")).lower(), a.get("note", "")),
    "give_hint": lambda ctx, a: give_hint_logic(ctx),
    "lookup_handout": lambda ctx, a: lookup_handout_logic(a.get("query", ""), ctx.unit),
}


# ---------- Agent 工具 ----------
@tool
def record_answer(ctx: RunContextWrapper[ClassContext], verdict: Literal["correct", "partial", "incorrect"],
                  note: str) -> str:
    """Record your judgment of the student's answer to the open question. Call it BEFORE you react to an answer.

    Args:
        verdict: correct = covers the key points; partial = some key points; incorrect = wrong or off-topic.
        note: A few words on what was right or missing.
    """
    return run_tool(ctx.context, SCENE, "record_answer", {"verdict": verdict, "note": note})


@tool
def give_hint(ctx: RunContextWrapper[ClassContext]) -> str:
    """Get a hint for the open question when the student is stuck or asks for help."""
    return run_tool(ctx.context, SCENE, "give_hint", {})


@tool
def lookup_handout(ctx: RunContextWrapper[ClassContext], query: str) -> str:
    """Search today's handout. Use it before answering any question from the student about the topic.

    Args:
        query: Words to search for, e.g. "green roof" or "why hotter at night".
    """
    return run_tool(ctx.context, SCENE, "lookup_handout", {"query": query})


def greeting(unit: Unit) -> str:
    if unit.week == 1:
        return WEEK1_GREETING
    if unit.review:
        first, last = unit.review_of[0], unit.review_of[-1]
        exam = "final exam" if unit.week == LAST_WEEK else "midterm"
        return (f"Good morning, everyone! This week we review weeks {first} to {last} before the {exam}. "
                "The review sheet is on your desk. Let me know when you're ready for my first question.")
    return (f"Good morning, everyone! Welcome to week {unit.week}. Today's topic is {unit.topic}. Please take a look "
            "at the handout on your desk, and let me know when you're ready for my first question.")


class Classroom(SceneDef):
    id = "classroom"
    icon = "🎓"
    energy_cost = 15
    player_role = "the student"
    readonly_tools = ("lookup_handout",)
    claims = {
        "record_answer": re.compile(r"\b(that'?s (exactly |absolutely |quite )?(right|correct)|exactly|perfect|well done|"
                                    r"(good|great|excellent) answer|not quite|that'?s not (quite )?(right|correct)|"
                                    r"partly (right|correct)|you'?re (absolutely )?(right|correct)|indeed|"
                                    r"(great|excellent|good|nice|wonderful) (idea|point|job|start|work|suggestion)|"
                                    r"you'?ve got (it|the key)|"
                                    # 宣布下課也算：還有題目開著卻下課，代表最後一題沒記分
                                    r"close (this|the) class|end (of )?(this |the )?class|that'?s all for today)\b", re.I),
        "give_hint": re.compile(r"\b(here'?s a (small |little )?hint|hint:)", re.I),
    }

    def tools(self):
        return [record_answer, give_hint, lookup_handout]

    def logic(self):
        return LOGIC

    unit = WEEK1

    def for_profile(self, profile) -> "Classroom":
        """依玩家檔案的週數換成這週的單元：講義、題目、開場白、選單上的副標題。"""
        week = calendar.week(profile.data["day"]) if profile is not None else 1
        unit = unit_for_week(week)
        if unit is self.unit:
            return self
        d = copy.copy(self)
        d.unit = unit
        d.subtitle = f"上課 · 第 {unit.week} 週：{unit.zh}"
        d.skill = SceneSkill(self.skill.name, {**self.skill.meta, "greeting": greeting(unit)}, self.skill.body)
        return d

    def card(self, profile) -> dict:
        return SceneDef.card(self.for_profile(profile), profile)

    def intro(self) -> dict:
        return {**super().intro(), "board": board(self.unit.week)}

    def new_context(self, profile=None) -> ClassContext:
        return ClassContext(unit=self.unit)

    def brief(self, ctx: ClassContext) -> str:
        qs = ctx.questions
        lines = [f"Today's topic: {ctx.unit.title} (week {ctx.unit.week})."]
        lines += [f"Q{i + 1}: closed ({ctx.verdicts[i]})." for i in range(min(ctx.current, len(qs)))]
        if ctx.finished:
            lines.append("All questions are done: thank the student and end the class.")
            return "\n".join(lines)
        i = ctx.current
        lines += [f"OPEN QUESTION (ask exactly this one, never invent other questions): {question_brief(i, ctx.unit)}",
                  f"Attempts so far: {ctx.attempts[i]} of {MAX_ATTEMPTS}.",
                  "- If you have not asked it yet (or the student says they are ready), ask it now in your own words.",
                  "- If the student's message answers it, call record_answer FIRST. Judge everything the student "
                  "has said about this question together.",
                  "- If the student asks for help, call give_hint."]
        lines += [f"Q{j + 1}: comes later (do not mention it)." for j in range(i + 1, len(qs))]
        return "\n".join(lines)

    def snapshot(self, ctx: ClassContext) -> dict:
        items = []
        for i, q in enumerate(ctx.questions):
            shown = i <= ctx.current
            closed = i < ctx.current
            active = i == ctx.current
            note = VERDICT_LABEL[ctx.verdicts[i]] if closed else (f"第 {ctx.attempts[i] + 1} 次作答" if active else "")
            items.append({"label": f"Q{i + 1} {q.text if shown else '……'}", "done": closed, "active": active,
                          "note": note})
        answered = sum(1 for v in ctx.verdicts if v)
        return {"objectives": {"title": "課堂問題 Questions", "items": items},
                "wallet": None,
                "panel": {"title": "課堂表現 Participation", "empty": "", "total": None,
                          "rows": [{"label": "已回答 Answered", "value": f"{answered}/{len(ctx.questions)}"},
                                   {"label": "提示 Hints", "value": str(ctx.hints)}]},
                "handout": {"title": ctx.unit.handout_title, "sections": ctx.unit.sections},
                "finished": ctx.finished}

    def grade(self, ctx: ClassContext) -> int:
        pts = sum(VERDICT_POINTS[v] for i, v in enumerate(ctx.verdicts) if v and i < ctx.current)
        return round(pts / len(ctx.questions) * 100)

    def judge(self, ctx: ClassContext) -> dict:
        items = []
        for i, q in enumerate(ctx.questions):
            v = ctx.verdicts[i] if i < ctx.current else None
            items.append({"label": f"Q{i + 1} {q.text}", "ok": v in ("correct", "partial"),
                          "note": v or "未作答 not answered"})
        grade = self.grade(ctx)
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(ctx.questions), "week": ctx.unit.week,
                "grade": grade, "hints": ctx.hints,
                "summary_line": f"課堂成績 {grade}%" + (f"（用了 {ctx.hints} 次提示）" if ctx.hints else "")}

    def profile_delta(self, ctx, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", [])}
        if any(ctx.verdicts):
            delta["grade"] = {COURSE: outcome["grade"]}
            delta["class_week"] = ctx.unit.week
        if outcome["grade"] >= 67:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Classroom()
SCENE.subtitle = f"上課 · 第 1 週：{WEEK1.zh}"
WEEK1_GREETING = SCENE.skill.meta["greeting"]
