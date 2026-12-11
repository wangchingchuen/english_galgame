"""口說考試的共同框架：期中考（scenes/midterm）和期末考（scenes/final）都用這裡，差別只在 ExamSpec（題目和評分表）。

- 考官沒有任何工具。玩家每講一句，程式先判斷這句是「回答」「請考官重複」還是「打招呼」，
  記下答案、換下一段（before_turn）。換段的固定題目和結束語由程式直接說（scripted_reply）；
  模型只負責臨場追問、用更簡單的話重講題目、回應打招呼。上課場景學到的：流程交給程式。
- 考官看不到分數，也不能打分數；考完才由另一個評分 Agent 只看「題目 + 評分表 + 學生答案」打分。
- 程式再用講義關鍵字和答案長度限制分數上限，評分 Agent 失敗、漏段、段號錯亂、語言不對都有備案。
"""
import random
import re
from dataclasses import dataclass, field

from pydantic import BaseModel, Field

from ai import llm
from ai.npc import NpcReply, is_not_english
from engine import calendar
from engine.context import SceneContext
from engine.profile import english_delta
from scenes.base import SceneDef

COURSE = calendar.COURSE


def g(*pats):
    return re.compile("|".join(pats), re.I)


@dataclass
class Part:
    key: str
    zh: str
    weight: int
    questions: list            # 題庫；追問那一段是空的（考官依答案臨場問）
    rubrics: list              # 和 questions 一一對應的 (評分表, 關鍵字組, 要答到幾組)；追問只有一個


@dataclass
class ExamSpec:
    kind: str                  # midterm / final（engine/calendar.EXAMS）
    zh: str                    # 期中考 / 期末考
    parts: list
    frames: dict               # 評分 Agent 沒給英文範例句時的句型（依 part key）
    course_words: list         # 評分 Agent 沒給單字時，從這裡挑學生沒用到的
    hint_card: list


CLARIFY = re.compile(r"\b(repeat|pardon|say (that|it) again|one more time|didn'?t (catch|understand|hear|get)|"
                     r"don'?t understand|what do you mean|more slowly|slower|explain the question|"
                     r"what does .{1,30} mean)\b", re.I)
SMALL_TALK = re.compile(r"^(\s*(hi|hello|hey|good (morning|afternoon|evening)|nice to meet you|thank you|thanks|"
                        r"ok(ay)?|i'?m ready|ready|yes|sure|let'?s (begin|start)|professor( novak)?)[\s.,!]*)+$", re.I)


@dataclass
class ExamContext(SceneContext):
    spec: ExamSpec = None
    picks: list = field(default_factory=lambda: [0, 0, 0, 0])   # 每段抽到題庫的第幾題（重播和測試固定 0）
    current: int = 0                      # 目前在問第幾段；等於段數代表考完
    answers: list = field(default_factory=lambda: [""] * 4)
    last: str = "start"                   # 上一句：start / answer / clarify / small_talk / non_english
    clarify: int = 0
    attended: bool = False                # 上過課 → 有提示卡
    class_best: int | None = None
    midterm: int | None = None            # 期末考的總成績要用到期中考
    parts: list = field(default_factory=list)   # 考完後每段的分數（grade_with 填）
    grader: str = ""                      # "agent" 或 "program"

    @property
    def finished(self) -> bool:
        return self.current >= len(self.spec.parts)


# ---------- 純邏輯 ----------
def question(ctx: ExamContext, i: int) -> str:
    p = ctx.spec.parts[i]
    return p.questions[ctx.picks[i]] if p.questions else ""


def rubric(ctx: ExamContext, i: int) -> tuple[str, list, int]:
    p = ctx.spec.parts[i]
    return p.rubrics[ctx.picks[i] if p.questions else 0]


def classify(text: str, current: int = 0) -> str:
    if current == 0 and SMALL_TALK.fullmatch(text.strip()):   # 開始作答之後，「Yes.」也算回答（追問常常是是非題）
        return "small_talk"
    if CLARIFY.search(text) and len(text.split()) <= 15:
        return "clarify"
    return "answer"


def record_turn(ctx: ExamContext, text: str) -> str:
    """玩家講一句：記成答案就換下一段。回傳判斷結果。"""
    if ctx.finished:
        return ctx.last
    if is_not_english(text):   # 不算作答；language guardrail 會請學生用英文（實測：之前會重複上一句換段台詞）
        ctx.last = "non_english"
        return ctx.last
    kind = classify(text, ctx.current)
    if kind == "answer":
        ctx.answers[ctx.current] = (ctx.answers[ctx.current] + " " + text).strip()
        ctx.current += 1
    elif kind == "clarify":
        ctx.clarify += 1
    ctx.last = kind
    return kind


def caps(ctx: ExamContext, i: int) -> tuple[int, int, int]:
    """程式端的分數上限：(內容上限 0-4, 語言上限 0-3, 答到幾組關鍵字)。"""
    ans = ctx.answers[i]
    words = len(ans.split())
    if not ans or is_not_english(ans):
        return 0, 0, 0
    _, groups, need = rubric(ctx, i)
    hits = sum(bool(x.search(ans)) for x in groups)
    content = 4 if hits >= need else (2 if hits else 1)
    lang = 3
    if words < 4:
        content, lang = min(content, 1), 0   # 一兩個字不算句子：語言 0 分
    elif words < 8:
        lang = 2
    return content, lang, hits


def points(ctx: ExamContext, i: int, content: int, lang: int) -> int:
    return round(ctx.spec.parts[i].weight * (0.6 * content / 4 + 0.4 * lang / 3))


def program_scores(ctx: ExamContext) -> list[dict]:
    """評分 Agent 失敗時：只用程式評分（關鍵字 + 長度），比較保守。"""
    out = []
    for i in range(len(ctx.spec.parts)):
        c_cap, l_cap, _ = caps(ctx, i)
        c, l = max(0, c_cap - 1) if c_cap == 4 else c_cap, min(l_cap, 2)
        out.append({"content": c, "language": l, "points": points(ctx, i, c, l),
                    "reason": "評分 Agent 沒有回應，用講義關鍵字和答案長度評分", "better": ""})
    return out


# ---------- 獨立的評分 Agent ----------
class PartScore(BaseModel):
    part: int = Field(description="Part number, 1 to 4.")
    content: int = Field(description="0 to 4. How well the answer meets the rubric.")
    language: int = Field(description="0 to 3. Grammar, vocabulary and full sentences.")
    reason: str = Field(description="One short sentence in Traditional Chinese (繁體中文) explaining the score.")
    model_answer_en: str = Field(description="An example answer IN ENGLISH (one or two sentences) that the "
                                             "student could say for this part. Never Chinese.")


class ExamScore(BaseModel):
    parts: list[PartScore]
    fluency: int = Field(description="-2 to 2 overall.")
    accuracy: int = Field(description="-2 to 2 overall grammar and word choice.")
    vocab: list[str] = Field(description="Up to 5 useful ENGLISH words or short phrases from the course, "
                                         "e.g. \"absorb\", \"vegetation\". Never Chinese, never sentences.")
    summary: str = Field(description="One sentence in Traditional Chinese (繁體中文) about the whole exam.")


GRADER_PROMPT = """
You are an independent grader for a university speaking exam taken by a Taiwanese exchange student.
You only see each question, its rubric and the student's answer. You never see the examiner.
Grade each part strictly by its rubric. content 0-4: 4 = meets the rubric fully, 2 = half, 0 = no answer
or off-topic. language 0-3: 3 = clear full sentences with few errors, 1 = single words or many errors.
Grade the meaning, not the accent. Write `reason` and `summary` in Traditional Chinese (繁體中文).
`model_answer_en` is ALWAYS English, even when the answer was already good: write a full-marks answer.
`vocab` lists 3 to 5 English words from the rubrics, e.g. "absorb", "vegetation", "waste heat".
"""


def grader_task(ctx: ExamContext) -> str:
    blocks = []
    for i in range(len(ctx.spec.parts)):
        q = question(ctx, i) or "A follow-up question from the examiner about the student's previous answer."
        blocks.append(f"<part number=\"{i + 1}\">\nQuestion: {q}\nRubric: {rubric(ctx, i)[0]}\n"
                      f"Student's answer: {ctx.answers[i] or '(no answer)'}\n</part>")
    return "\n".join(blocks)


def merge(ctx: ExamContext, s: ExamScore) -> list[dict]:
    """評分 Agent 的分數 → 限制範圍、套上程式的上限。少了哪一段就用程式評分補上。"""
    n = len(ctx.spec.parts)
    by_part = {p.part: p for p in s.parts}
    if not set(by_part) <= set(range(1, n + 1)) or len(by_part) < len(s.parts):
        # 實測：段號從 0 開始編，全部對不上 → 段號不可信時照回傳的順序對應
        by_part = {i + 1: p for i, p in enumerate(s.parts[:n])}
    fallback = program_scores(ctx)
    out = []
    for i in range(n):
        p = by_part.get(i + 1)
        if p is None:
            out.append({**fallback[i], "reason": "評分 Agent 漏了這一段，用講義關鍵字和答案長度評分"})
            continue
        c_cap, l_cap, _ = caps(ctx, i)
        c, l = max(0, min(c_cap, int(p.content))), max(0, min(l_cap, int(p.language)))
        out.append({"content": c, "language": l, "points": points(ctx, i, c, l), "reason": p.reason.strip(),
                    "better": p.model_answer_en.strip(), "capped": int(p.content) > c or int(p.language) > l})
    return out


WORD = re.compile(r"[A-Za-z][A-Za-z' -]{1,30}")


def overall(ctx: ExamContext, s: ExamScore) -> dict:
    """整體英文表現：上限跟著考試分數走（實測 9 分的考卷，評分 Agent 還給流暢度 +1）；
    單字和範例句只留英文（實測會回一整句中文、單字回空的 → 用固定句型和講義關鍵字補上）。"""
    total = sum(p["points"] for p in ctx.parts)
    top = 2 if total >= 80 else 1 if total >= 60 else 0 if total >= 40 else -1
    c = lambda v: max(-2, min(top, int(v)))
    for p in ctx.parts:
        if p.get("better") and is_not_english(p["better"]):
            p["better"] = ""
    tips = [f"Part {i + 1} 可以這樣說：「{p['better'] or ctx.spec.frames[ctx.spec.parts[i].key]}」"
            for i, p in enumerate(ctx.parts) if p["content"] < 4 or p.get("better")]
    vocab = [w.strip() for w in s.vocab if WORD.fullmatch(w.strip()) and len(w.split()) <= 3]
    if not vocab:
        said = " ".join(ctx.answers).lower()
        vocab = [w for w in ctx.spec.course_words if w not in said][:4]
    return {"fluency": c(s.fluency), "politeness": 0, "accuracy": c(s.accuracy),
            "vocab": list(dict.fromkeys(vocab))[:5], "tips": tips[:3], "summary": s.summary.strip()}


class ExamScene(SceneDef):
    """期中、期末考共用。子類別只要給 id 和 spec。"""
    icon = "📝"
    energy_cost = 20
    player_role = "the student"
    once = True
    spec: ExamSpec = None

    def visible(self, profile) -> bool:
        return profile is None or not calendar.exam_taken(profile.data, self.spec.kind)

    def available(self, profile) -> tuple[bool, str]:
        st = calendar.exam_status(profile.data, self.spec.kind)
        if st["in_days"] > 0:
            return False, f"{self.spec.zh}在{st['label']}（還有 {st['in_days']} 天）"
        if st["in_days"] < 0:
            return False, "已經錯過考試了"
        return super().available(profile)

    def tools(self):
        return []

    def logic(self):
        return {}

    def new_context(self, profile=None) -> ExamContext:
        n = len(self.spec.parts)
        ctx = ExamContext(spec=self.spec, picks=[0] * n, answers=[""] * n)
        if profile is not None:
            ctx.picks = [random.randrange(len(p.questions)) if p.questions else 0 for p in self.spec.parts]
            classes = profile.data.get("grades", {}).get(COURSE, [])
            ctx.attended, ctx.class_best = bool(classes), (max(classes) if classes else None)
            ctx.midterm = profile.data.get("exams", {}).get(COURSE)
        return ctx

    def before_turn(self, ctx: ExamContext, text: str) -> None:
        record_turn(ctx, text)

    def scripted_reply(self, ctx: ExamContext):
        # 實測：狀態寫了「考試結束，說再見」，考官還是又追問了一題 → 結束語由程式說
        if ctx.finished:
            return NpcReply(line=self.closing_line(), emotion="neutral")
        # 實測：狀態寫「問第 3 段」，考官卻又問了一次第 2 段，後面的答案全部對錯段 → 換段的固定題目由程式念
        q = question(ctx, ctx.current)
        if ctx.last == "answer" and q:
            return NpcReply(line=f"Thank you. Now, part {ctx.current + 1}. {q}", emotion="neutral")
        return None

    def brief(self, ctx: ExamContext) -> str:
        parts = ctx.spec.parts
        if ctx.finished:
            return ("The exam is over. Thank the student, say the results will be in their report card, and say "
                    "goodbye. Do NOT comment on how well they did.")
        i = ctx.current
        q = question(ctx, i)
        head = f"Part {i + 1} of {len(parts)} ({parts[i].key})."
        if ctx.last == "clarify":
            what = (f"repeat this question with simpler words: \"{q}\"" if q
                    else "repeat your follow-up question with simpler words")
            return f"{head} The student asked you to repeat or explain. Now {what}. No hints."
        if ctx.last == "small_talk":
            what = f"ask: \"{q}\"" if q else "ask your follow-up question again"
            return f"{head} The student only greeted you or said they are ready. Reply briefly, then {what}."
        if ctx.last in ("start", "non_english"):
            return f"{head} You already asked: \"{q}\". Wait for the answer; if asked, repeat it."
        if not q:   # 追問：依上一段的答案臨場問
            return (f"The student answered part {i}: \"{ctx.answers[i - 1][:400]}\"\n"
                    f"{head} Say \"Thank you.\", then ask ONE short follow-up question about what they just said "
                    "(ask why, ask for an example, or ask about one problem with their idea). Do not give your "
                    "opinion or any facts.")
        return (f"The student answered part {i}. {head} Say only \"Thank you.\" or \"Alright.\" (no feedback), "
                f"then ask exactly this question: \"{q}\"")

    # ---------- 畫面 ----------
    def snapshot(self, ctx: ExamContext) -> dict:
        items = []
        parts = ctx.spec.parts
        for i, p in enumerate(parts):
            done = bool(ctx.answers[i]) and i < ctx.current
            items.append({"label": f"Part {i + 1} {p.zh}（{p.weight} 分）", "done": done,
                          "active": i == ctx.current, "note": "已作答" if done else ""})
        answered = sum(1 for a in ctx.answers if a)
        snap = {"objectives": {"title": "考試 Exam parts", "items": items}, "wallet": None,
                "panel": {"title": "考試進度 Progress", "empty": "", "total": None,
                          "rows": [{"label": "已作答 Answered", "value": f"{answered}/{len(parts)}"},
                                   {"label": "請考官重複 Repeats", "value": str(ctx.clarify)}]},
                "handout": None, "finished": ctx.finished}
        if ctx.attended:   # 上過課才有提示卡
            snap["handout"] = {"title": "重點提示卡 · 上課筆記", "button": "提示卡 Hint card", "icon": "🗒️",
                               "sections": ctx.spec.hint_card}
        return snap

    # ---------- 評分與結果 ----------
    async def grade_with(self, preset, ctx: ExamContext, transcript, usage=None) -> dict | None:
        if not any(ctx.answers):
            ctx.parts, ctx.grader = program_scores(ctx), "program"
            return None
        try:
            resp = await llm.call("exam", system=GRADER_PROMPT.strip(), schema=ExamScore, usage=usage, preset=preset,
                                  messages=[{"role": "user", "content": grader_task(ctx)}])
            s: ExamScore = resp.parsed_output
            ctx.parts, ctx.grader = merge(ctx, s), "agent"
        except Exception as e:   # 網路斷線、API 錯誤：只用程式評分，考試成績照樣出來
            print(f"[exam grader] {type(e).__name__}: {e}")
            ctx.parts, ctx.grader = program_scores(ctx), "program"
            return None
        return overall(ctx, s)

    def total(self, ctx: ExamContext) -> int:
        return sum(p["points"] for p in ctx.parts)

    def course_note(self, ctx: ExamContext, total: int) -> str:
        if ctx.class_best is None:
            return f"📊 還沒上過課：{COURSE} 總成績的上課部分是 0，去上課可以拉高"
        course = round(ctx.class_best * calendar.CLASS_WEIGHT + total * calendar.EXAM_WEIGHT)
        return (f"📊 {COURSE} 總成績 = 上課 {ctx.class_best} × 40% + 期中考 {total} × 60% = "
                f"{course}（{calendar.letter(course)}）")

    def judge(self, ctx: ExamContext) -> dict:
        if not ctx.parts:
            ctx.parts, ctx.grader = program_scores(ctx), "program"
        items = []
        for i, (part, s) in enumerate(zip(ctx.spec.parts, ctx.parts)):
            note = (f"內容 {s['content']}/4 · 語言 {s['language']}/3 → {s['points']}/{part.weight} 分"
                    + (f"｜{s['reason']}" if s.get("reason") else ""))
            items.append({"label": f"Part {i + 1} {part.zh}", "ok": s["points"] >= part.weight * 0.6,
                          "note": note if ctx.answers[i] else "沒有作答 not answered"})
        total = self.total(ctx)
        notes = []
        if ctx.grader == "program":
            notes.append("⚠️ 評分 Agent 沒有回應，這次只用講義關鍵字和答案長度評分（比較保守）")
        if any(p.get("capped") for p in ctx.parts):
            notes.append("✂️ 有幾段評分 Agent 給得比較高，但答案缺了講義的重點或太短，程式把分數壓回上限")
        notes.append(self.course_note(ctx, total))
        # completed = 及格的段數（實測：用「作答段數」的話，57 分不及格也會顯示「任務完成！」）
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(items),
                "grade": total, "notes": notes,
                "summary_line": f"{self.spec.zh} {total} 分（{calendar.letter(total)}）"}

    def profile_delta(self, ctx, outcome, score) -> dict:
        key = "exam" if self.spec.kind == "midterm" else "final"
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), key: {COURSE: outcome["grade"]}}
        if outcome["grade"] >= 70:
            delta["relationships"] = {self.npc: 1}
        return delta
