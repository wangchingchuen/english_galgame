"""上課場景：Professor Grant 依講義問 3 個問題。

- 題目由程式出：開場就打開第 1 題，寫進教授每輪看到的狀態；一題結束，record_answer 的結果直接附上下一題。
  （第一版讓教授自己呼叫 ask_question 拿題目，7B 模型直接自己編題目，整堂課卡住，所以改成程式出題）
- 作答次數、提示次數、什麼時候換下一題，都由程式決定（ClassContext）
- 答得對不對由教授（LLM）依照講義的重點判斷，因為要看意思而不是字面；但最多兩次機會、不能跳題，由程式控管
- 講義是唯一的知識來源：教授回答學生的問題前要用 lookup_handout 查
"""
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from agents import RunContextWrapper

from ai.npc import tool
from engine.context import SceneContext
from engine.profile import english_delta
from scenes.base import SceneDef, run_tool

COURSE = "ENV 101"
HANDOUT_FILE = Path(__file__).with_name("handout.md")
MAX_ATTEMPTS = 2
VERDICT_POINTS = {"correct": 1.0, "partial": 0.5, "incorrect": 0.0}
VERDICT_LABEL = {"correct": "✅ correct", "partial": "🟡 partial", "incorrect": "❌ incorrect"}


@dataclass
class Question:
    text: str
    key_points: str
    hint: str
    section: int


QUESTIONS = [
    Question("In your own words, what is an urban heat island?",
             "A city (urban area) is warmer / hotter than the countryside (rural area) around it. "
             "That alone is a CORRECT answer. (The night-time difference is extra, never required.)",
             "Compare the temperature in the city with the area around the city. Section 1 can help.", 1),
    Question("Can you give me two reasons why cities are hotter?",
             "Any TWO of: dark surfaces like roads/asphalt/roofs absorb sunlight; fewer trees or less vegetation "
             "(less shade, less evaporation); tall buildings trap warm air and block wind; waste heat from cars, "
             "air conditioners, factories. One reason only = partial.",
             "Look at section 2. Think about the color of roads, and about trees.", 2),
    Question("If you could change one thing on our campus to make it cooler, what would you do, and why?",
             "One solution (trees/parks, green roofs, cool or light-colored roofs or pavement, less car traffic, "
             "or another sensible idea) AND a reason that explains how it cools (shade, reflects sunlight, "
             "less waste heat...). A solution without any reason = partial.",
             "Pick one idea from section 4 and say how it helps to cool the campus.", 4),
]


def load_handout() -> tuple[str, list[dict]]:
    text = HANDOUT_FILE.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ").strip()
    sections = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        heading, _, body = block.partition("\n")
        sections.append({"heading": heading.strip(), "text": body.strip()})
    return title, sections


HANDOUT_TITLE, HANDOUT = load_handout()


@dataclass
class ClassContext(SceneContext):
    current: int = 0                 # 目前開放作答的題目 index；等於題數時代表全部結束
    attempts: list = field(default_factory=lambda: [0] * len(QUESTIONS))
    verdicts: list = field(default_factory=lambda: [None] * len(QUESTIONS))
    hints: int = 0

    @property
    def finished(self) -> bool:
        return self.current >= len(QUESTIONS)


# ---------- 純邏輯 ----------
def question_brief(i: int) -> str:
    q = QUESTIONS[i]
    return (f"Q{i + 1} of {len(QUESTIONS)}: \"{q.text}\"\n"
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
                   f"\"{QUESTIONS[ctx.current].text}\" Do NOT explain or hint at its answer.")
        return f"Q{n} closed as {verdict}. Give one or two sentences of feedback on THIS answer only. {nxt}"
    left = MAX_ATTEMPTS - ctx.attempts[i]
    return (f"Recorded Q{n} attempt {ctx.attempts[i]} as {verdict}. The question stays open "
            f"({left} more try). Say what was good, and ask for the missing part. Do not give the answer yet.")


def give_hint_logic(ctx: ClassContext) -> str:
    if ctx.finished:
        return "No question is open, so there is nothing to hint."
    ctx.hints += 1
    return f"Hint for Q{ctx.current + 1} (say it in your own words): {QUESTIONS[ctx.current].hint}"


def lookup_handout_logic(query: str) -> str:
    words = {w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2}
    scored = []
    for s in HANDOUT:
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
    "lookup_handout": lambda ctx, a: lookup_handout_logic(a.get("query", "")),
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

    def new_context(self, profile=None) -> ClassContext:
        return ClassContext()

    def brief(self, ctx: ClassContext) -> str:
        lines = [f"Q{i + 1}: closed ({ctx.verdicts[i]})." for i in range(min(ctx.current, len(QUESTIONS)))]
        if ctx.finished:
            lines.append("All questions are done: thank the student and end the class.")
            return "\n".join(lines)
        i = ctx.current
        lines += [f"OPEN QUESTION (ask exactly this one, never invent other questions): {question_brief(i)}",
                  f"Attempts so far: {ctx.attempts[i]} of {MAX_ATTEMPTS}.",
                  "- If you have not asked it yet (or the student says they are ready), ask it now in your own words.",
                  "- If the student's message answers it, call record_answer FIRST. Judge everything the student "
                  "has said about this question together.",
                  "- If the student asks for help, call give_hint."]
        lines += [f"Q{j + 1}: comes later (do not mention it)." for j in range(i + 1, len(QUESTIONS))]
        return "\n".join(lines)

    def snapshot(self, ctx: ClassContext) -> dict:
        items = []
        for i, q in enumerate(QUESTIONS):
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
                          "rows": [{"label": "已回答 Answered", "value": f"{answered}/{len(QUESTIONS)}"},
                                   {"label": "提示 Hints", "value": str(ctx.hints)}]},
                "handout": {"title": HANDOUT_TITLE, "sections": HANDOUT},
                "finished": ctx.finished}

    def grade(self, ctx: ClassContext) -> int:
        pts = sum(VERDICT_POINTS[v] for i, v in enumerate(ctx.verdicts) if v and i < ctx.current)
        return round(pts / len(QUESTIONS) * 100)

    def judge(self, ctx: ClassContext) -> dict:
        items = []
        for i, q in enumerate(QUESTIONS):
            v = ctx.verdicts[i] if i < ctx.current else None
            items.append({"label": f"Q{i + 1} {q.text}", "ok": v in ("correct", "partial"),
                          "note": v or "未作答 not answered"})
        grade = self.grade(ctx)
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(QUESTIONS),
                "grade": grade, "hints": ctx.hints,
                "summary_line": f"課堂成績 {grade}%" + (f"（用了 {ctx.hints} 次提示）" if ctx.hints else "")}

    def profile_delta(self, ctx, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", [])}
        if any(ctx.verdicts):
            delta["grade"] = {COURSE: outcome["grade"]}
        if outcome["grade"] >= 67:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Classroom()
