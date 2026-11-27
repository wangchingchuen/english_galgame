"""期中口說考：Professor Novak 問 4 段，獨立的評分 Agent 打分數。

- 考官沒有任何工具。玩家每講一句，程式先判斷這句是「回答」「請考官重複」還是「打招呼」，
  記下答案、換下一段（before_turn），再在狀態裡告訴考官要說什麼。上課場景學到的：流程交給程式。
- 考官看不到分數，也不能打分數；考完才由另一個評分 Agent 只看「題目 + 評分表 + 學生答案」打分，
  看不到考官的台詞，也不受考官客不客氣影響。
- 程式再用講義關鍵字和答案長度限制分數上限（評分 Agent 太寬鬆時壓回來），評分 Agent 失敗就只用程式評分。
"""
import random
import re
from dataclasses import dataclass, field

from pydantic import BaseModel, Field
from agents import Agent, Runner

from ai.npc import NpcReply, is_not_english
from engine import calendar
from engine.context import SceneContext
from engine.profile import english_delta
from scenes.base import SceneDef

COURSE = calendar.COURSE


@dataclass
class Part:
    key: str
    zh: str
    weight: int
    questions: list            # 題庫（考官的追問那一段是空的：題目由考官依答案自己問）
    rubric: str                # 給評分 Agent
    groups: list = field(default_factory=list)   # 關鍵字組：答到幾組
    need: int = 0              # 要答到幾組才可能拿滿分內容分


def _g(*pats):
    return re.compile("|".join(pats), re.I)


PARTS = [
    Part("intro", "暖身：自我介紹", 10,
         ["Could you please introduce yourself? Tell me where you are from and what you are studying here."],
         "Full marks: says where they are from AND what they study, in full sentences.",
         [_g(r"\bfrom\b", r"\bhometown\b", r"\bborn\b", r"\bgrew up\b"),
          _g(r"\bstud(y|ying|ies|ent)\b", r"\bmajor", r"\bexchange\b", r"\bcourse\b")], 2),
    Part("content", "講義內容", 35,
         ["Can you explain why cities are often hotter than the countryside? Please give two reasons.",
          "What is an urban heat island, and why is the temperature difference often bigger at night?"],
         "",   # 依題目決定（CONTENT_RUBRIC）
         [], 2),
    Part("opinion", "你的看法", 35,
         ["Which idea from our course would work best to cool down your hometown, and why?"],
         "Full marks: names one concrete solution (trees/parks, green roofs, cool or light-coloured roofs or "
         "pavement, public transport...) AND explains how it lowers the temperature, ideally with an example "
         "from their hometown. A solution without a reason is at most 2.",
         [_g(r"\btrees?\b", r"\bparks?\b", r"green roof", r"\broofs?\b", r"\bwhite\b", r"light[- ]colou?r",
             r"\bpavement\b", r"public transport", r"\bbus(es)?\b", r"\bmetro\b", r"\bmrt\b", r"\bbikes?\b",
             r"\bplants?\b", r"\bgarden", r"\bfountain", r"\bwater\b", r"\bshade\b"),
          _g(r"\bbecause\b", r"\bso\b", r"\bsince\b", r"\bthat way\b", r"\breflect", r"\bshade\b", r"\babsorb",
             r"\bcool(er|s|ing)?\b", r"\blower\b", r"\bless (heat|hot|cars?)\b", r"\bevaporat")], 2),
    Part("followup", "追問", 20, [],
         "Full marks: answers the examiner's follow-up question directly, with a reason or an example.",
         [], 0),
]

CONTENT = {   # 講義內容的兩題：各自的評分表和關鍵字
    0: ("Full marks: TWO correct reasons from the handout: dark surfaces (asphalt, roofs) absorb sunlight; "
        "fewer trees / less vegetation (less shade and evaporation); tall buildings trap warm air and block "
        "wind; waste heat from cars, air conditioners, factories. One reason = at most 2.",
        [_g(r"\bdark\b", r"\basphalt\b", r"\broads?\b", r"\babsorb", r"\bblack\b", r"\bconcrete\b"),
         _g(r"\btrees?\b", r"\bvegetation\b", r"\bplants?\b", r"\bgreen\b", r"\bshade\b", r"\bparks?\b"),
         _g(r"\bbuildings?\b", r"\btrap", r"\bwind\b", r"\btall\b"),
         _g(r"\bcars?\b", r"air[- ]?condition", r"\bfactor(y|ies)\b", r"waste heat", r"\btraffic\b", r"\bmachines?\b")]),
    1: ("Full marks: (1) a city is warmer than the countryside around it, AND (2) at night roads and buildings "
        "slowly release the heat they stored during the day. Only one of the two = at most 2.",
        [_g(r"\b(warmer|hotter|higher temperature)\b.*\b(countryside|rural|around|outside|suburbs?|villages?)\b",
            r"\b(countryside|rural|suburbs?)\b.*\b(cooler|colder|lower)\b"),
         _g(r"\brelease", r"\bstored?\b", r"\bslowly\b", r"\bgive (off|back)\b", r"\bkeep (the )?heat\b",
            r"\bhold", r"\bat night\b.*\bheat\b", r"\bheat\b.*\bat night\b")]),
}

FIXED_CONTENT = 0   # 重播和測試用固定題目

CLARIFY = re.compile(r"\b(repeat|pardon|say (that|it) again|one more time|didn'?t (catch|understand|hear|get)|"
                     r"don'?t understand|what do you mean|more slowly|slower|explain the question|"
                     r"what does .{1,30} mean)\b", re.I)
SMALL_TALK = re.compile(r"^(\s*(hi|hello|hey|good (morning|afternoon|evening)|nice to meet you|thank you|thanks|"
                        r"ok(ay)?|i'?m ready|ready|yes|sure|let'?s (begin|start)|professor( novak)?)[\s.,!]*)+$", re.I)


@dataclass
class ExamContext(SceneContext):
    content_q: int = FIXED_CONTENT
    current: int = 0                      # 目前在問第幾段；等於段數代表考完
    answers: list = field(default_factory=lambda: [""] * len(PARTS))
    last: str = "start"                   # 上一句玩家的話被判成：start / answer / clarify / small_talk
    clarify: int = 0
    attended: bool = False                # 上過課 → 有提示卡
    class_best: int | None = None
    parts: list = field(default_factory=list)   # 考完後每段的分數（grade_with 填）
    grader: str = ""                      # "agent" 或 "program"

    @property
    def finished(self) -> bool:
        return self.current >= len(PARTS)


# ---------- 純邏輯 ----------
def question(ctx: ExamContext, i: int) -> str:
    p = PARTS[i]
    return p.questions[ctx.content_q] if p.key == "content" else (p.questions[0] if p.questions else "")


def rubric(ctx: ExamContext, i: int) -> tuple[str, list, int]:
    p = PARTS[i]
    if p.key == "content":
        r, groups = CONTENT[ctx.content_q]
        return r, groups, p.need
    return p.rubric, p.groups, p.need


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
    hits = sum(bool(g.search(ans)) for g in groups)
    content = 4 if hits >= need else (2 if hits else 1)
    lang = 3
    if words < 4:
        content, lang = min(content, 1), 0   # 一兩個字不算句子：語言 0 分
    elif words < 8:
        lang = 2
    return content, lang, hits


def points(i: int, content: int, lang: int) -> int:
    return round(PARTS[i].weight * (0.6 * content / 4 + 0.4 * lang / 3))


def program_scores(ctx: ExamContext) -> list[dict]:
    """評分 Agent 失敗時：只用程式評分（關鍵字 + 長度），比較保守。"""
    out = []
    for i in range(len(PARTS)):
        c_cap, l_cap, _ = caps(ctx, i)
        c, l = max(0, c_cap - 1) if c_cap == 4 else c_cap, min(l_cap, 2)
        out.append({"content": c, "language": l, "points": points(i, c, l),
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
    for i, p in enumerate(PARTS):
        q = question(ctx, i) or "A follow-up question from the examiner about the student's part 3 answer."
        blocks.append(f"<part number=\"{i + 1}\">\nQuestion: {q}\nRubric: {rubric(ctx, i)[0]}\n"
                      f"Student's answer: {ctx.answers[i] or '(no answer)'}\n</part>")
    return "\n".join(blocks)


def merge(ctx: ExamContext, s: ExamScore) -> list[dict]:
    """評分 Agent 的分數 → 限制範圍、套上程式的上限。少了哪一段就用程式評分補上。"""
    by_part = {p.part: p for p in s.parts}
    if not set(by_part) <= set(range(1, len(PARTS) + 1)) or len(by_part) < len(s.parts):
        # 實測：段號從 0 開始編，全部對不上 → 段號不可信時照回傳的順序對應
        by_part = {i + 1: p for i, p in enumerate(s.parts[:len(PARTS)])}
    fallback = program_scores(ctx)
    out = []
    for i in range(len(PARTS)):
        p = by_part.get(i + 1)
        if p is None:
            out.append({**fallback[i], "reason": "評分 Agent 漏了這一段，用講義關鍵字和答案長度評分"})
            continue
        c_cap, l_cap, _ = caps(ctx, i)
        c, l = max(0, min(c_cap, int(p.content))), max(0, min(l_cap, int(p.language)))
        out.append({"content": c, "language": l, "points": points(i, c, l), "reason": p.reason.strip(),
                    "better": p.model_answer_en.strip(), "capped": int(p.content) > c or int(p.language) > l})
    return out


FRAMES = {   # 評分 Agent 沒給英文範例句時的句型
    "intro": "I'm from ___ in Taiwan, and I'm an exchange student here. I study ___.",
    "content": "One reason is that ___. Another reason is that ___.",
    "opinion": "I think ___ would work best in my hometown, because ___. For example, ___.",
    "followup": "That's a good question. I think ___, because ___.",
}
COURSE_WORDS = ["absorb", "vegetation", "waste heat", "reflect", "evaporate", "pavement", "green roof", "rural"]
WORD = re.compile(r"[A-Za-z][A-Za-z' -]{1,30}")


def overall(ctx: ExamContext, s: ExamScore) -> dict:
    """整體英文表現：上限跟著考試分數走（實測 9 分的考卷，評分 Agent 還給流暢度 +1）；
    單字和範例句只留英文（實測會回一整句中文）。"""
    total = sum(p["points"] for p in ctx.parts)
    top = 2 if total >= 80 else 1 if total >= 60 else 0 if total >= 40 else -1
    c = lambda v: max(-2, min(top, int(v)))
    for p in ctx.parts:
        if p.get("better") and is_not_english(p["better"]):
            p["better"] = ""
    # 實測：評分 Agent 把範例句寫成中文、單字回空的 → 程式用固定句型和講義關鍵字補上
    tips = [f"Part {i + 1} 可以這樣說：「{p['better'] or FRAMES[PARTS[i].key]}」"
            for i, p in enumerate(ctx.parts) if p["content"] < 4 or p.get("better")]
    vocab = [w.strip() for w in s.vocab if WORD.fullmatch(w.strip()) and len(w.split()) <= 3]
    if not vocab:
        said = " ".join(ctx.answers).lower()
        vocab = [w for w in COURSE_WORDS if w not in said][:4]
    return {"fluency": c(s.fluency), "politeness": 0, "accuracy": c(s.accuracy),
            "vocab": list(dict.fromkeys(vocab))[:5], "tips": tips[:3], "summary": s.summary.strip()}


class Midterm(SceneDef):
    id = "midterm"
    icon = "📝"
    energy_cost = 20
    player_role = "the student"
    once = True

    def visible(self, profile) -> bool:
        return profile is None or not calendar.exam_taken(profile.data)

    def available(self, profile) -> tuple[bool, str]:
        st = calendar.exam_status(profile.data)
        if st["in_days"] > 0:
            return False, f"期中考在{st['label']}（還有 {st['in_days']} 天）"
        if st["in_days"] < 0:
            return False, "已經錯過考試了"
        return super().available(profile)

    def tools(self):
        return []

    def logic(self):
        return {}

    def new_context(self, profile=None) -> ExamContext:
        ctx = ExamContext()
        if profile is not None:
            ctx.content_q = random.randrange(len(PARTS[1].questions))
            classes = profile.data.get("grades", {}).get(COURSE, [])
            ctx.attended, ctx.class_best = bool(classes), (max(classes) if classes else None)
        return ctx

    def before_turn(self, ctx: ExamContext, text: str) -> None:
        record_turn(ctx, text)

    def scripted_reply(self, ctx: ExamContext):
        # 實測：狀態寫了「考試結束，說再見」，考官還是又追問了一題，下一輪還自己回答了 → 結束語由程式說
        if ctx.finished:
            return NpcReply(line=self.closing_line(), emotion="neutral")
        # 實測：學生答完第 2 段，狀態寫「問第 3 段」，考官卻又問了一次第 2 段，後面的答案全部對錯段
        # → 換段的固定題目由程式念（真的考試也是照稿念）；追問、重講題目、打招呼才交給模型
        q = question(ctx, ctx.current)
        if ctx.last == "answer" and q:
            return NpcReply(line=f"Thank you. Now, part {ctx.current + 1}. {q}", emotion="neutral")
        return None

    def brief(self, ctx: ExamContext) -> str:
        n = len(PARTS)
        if ctx.finished:
            return ("The exam is over. Thank the student, say the results will be in their report card, and say "
                    "goodbye. Do NOT comment on how well they did.")
        i = ctx.current
        q = question(ctx, i)
        head = f"Part {i + 1} of {n} ({PARTS[i].key})."
        if ctx.last == "clarify":
            what = (f"repeat this question with simpler words: \"{q}\"" if q
                    else "repeat your follow-up question with simpler words")
            return f"{head} The student asked you to repeat or explain. Now {what}. No hints."
        if ctx.last == "small_talk":
            what = f"ask: \"{q}\"" if q else "ask your follow-up question again"
            return f"{head} The student only greeted you or said they are ready. Reply briefly, then {what}."
        if ctx.last == "start":
            return f"{head} You already asked: \"{q}\". Wait for the answer; if asked, repeat it."
        # 上一句是回答
        if PARTS[i].key == "followup":
            return (f"The student answered part {i}: \"{ctx.answers[i - 1][:400]}\"\n"
                    f"{head} Say \"Thank you.\", then ask ONE short follow-up question about what they just said "
                    "(ask why, ask for an example, or ask about one problem with their idea). Do not give your "
                    "opinion or any facts.")
        return (f"The student answered part {i}. {head} Say only \"Thank you.\" or \"Alright.\" (no feedback), "
                f"then ask exactly this question: \"{q}\"")

    # ---------- 畫面 ----------
    def snapshot(self, ctx: ExamContext) -> dict:
        items = []
        for i, p in enumerate(PARTS):
            done = bool(ctx.answers[i]) and i < ctx.current
            items.append({"label": f"Part {i + 1} {p.zh}（{p.weight} 分）", "done": done,
                          "active": i == ctx.current, "note": "已作答" if done else ""})
        answered = sum(1 for i in range(len(PARTS)) if ctx.answers[i])
        snap = {"objectives": {"title": "考試 Exam parts", "items": items}, "wallet": None,
                "panel": {"title": "考試進度 Progress", "empty": "", "total": None,
                          "rows": [{"label": "已作答 Answered", "value": f"{answered}/{len(PARTS)}"},
                                   {"label": "請考官重複 Repeats", "value": str(ctx.clarify)}]},
                "handout": None, "finished": ctx.finished}
        if ctx.attended:   # 上過課才有提示卡
            snap["handout"] = {"title": "重點提示卡 · 上課筆記", "button": "提示卡 Hint card", "icon": "🗒️",
                               "sections": HINT_CARD}
        return snap

    # ---------- 評分與結果 ----------
    async def grade_with(self, provider, ctx: ExamContext, transcript) -> dict | None:
        if not any(ctx.answers):
            ctx.parts, ctx.grader = program_scores(ctx), "program"
            return None
        try:
            agent = Agent(name="Grader", instructions=GRADER_PROMPT, model=provider.build(), output_type=ExamScore)
            s: ExamScore = (await Runner.run(agent, grader_task(ctx), max_turns=1)).final_output
            ctx.parts, ctx.grader = merge(ctx, s), "agent"
        except Exception as e:   # CPU 上逾時、JSON 壞掉：只用程式評分，考試成績照樣出來
            print(f"[exam grader] {type(e).__name__}: {e}")
            ctx.parts, ctx.grader = program_scores(ctx), "program"
            return None
        return overall(ctx, s)

    def total(self, ctx: ExamContext) -> int:
        return sum(p["points"] for p in ctx.parts)

    def judge(self, ctx: ExamContext) -> dict:
        if not ctx.parts:
            ctx.parts, ctx.grader = program_scores(ctx), "program"
        items = []
        for i, (part, s) in enumerate(zip(PARTS, ctx.parts)):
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
        if ctx.class_best is not None:
            course = round(ctx.class_best * calendar.CLASS_WEIGHT + total * calendar.EXAM_WEIGHT)
            notes.append(f"📊 {COURSE} 總成績 = 上課 {ctx.class_best} × 40% + 期中考 {total} × 60% = "
                         f"{course}（{calendar.letter(course)}）")
        else:
            notes.append(f"📊 還沒上過課：{COURSE} 總成績的上課部分（40%）是 0，去上課可以拉高")
        # completed = 及格的段數（實測：用「作答段數」的話，57 分不及格也會顯示「任務完成！」）
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(PARTS),
                "grade": total, "notes": notes,
                "summary_line": f"期中考 {total} 分（{calendar.letter(total)}）"}

    def profile_delta(self, ctx, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), "exam": {COURSE: outcome["grade"]}}
        if outcome["grade"] >= 70:
            delta["relationships"] = {self.npc: 1}
        return delta


HINT_CARD = [
    {"heading": "城市為什麼比較熱", "text": "dark surfaces absorb sunlight · fewer trees, less shade · "
                                           "tall buildings trap warm air · waste heat from cars and air conditioners"},
    {"heading": "晚上為什麼差更多", "text": "roads and buildings store heat during the day and release it slowly at night"},
    {"heading": "可以怎麼做", "text": "plant trees · green roofs · cool (light-coloured) roofs and pavement · "
                                    "better public transport"},
    {"heading": "好用的句型", "text": "One reason is that… · Another reason is… · I think … would work best "
                                  "because… · For example, in my hometown…"},
]

SCENE = Midterm()
