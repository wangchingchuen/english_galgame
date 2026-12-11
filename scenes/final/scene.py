"""期末口說考（第 10 週星期五）：同一位考官 Professor Novak、同一套框架（scenes/exam.py），題目比期中考難：
「講義內容」從第 6～9 週的單元抽一題，再比較兩個解決辦法，最後追問。"""
from engine import calendar
from scenes.classroom.units import REASON, SOLUTIONS, UNITS, exam_items
from scenes.exam import ExamContext, ExamScene, ExamSpec, Part, g

COURSE = calendar.COURSE
WEEKS = (6, 7, 8, 9)
ITEMS = exam_items(WEEKS)

COMPARE = g(r"\bbetter\b", r"\bcheaper\b", r"\bmore\b", r"\bless\b", r"\bthan\b", r"\bbut\b", r"\bwhile\b",
            r"\bhowever\b", r"\bcompared?\b", r"\bon the other hand\b")
ENJOY = g(r"\benjoy", r"\blike[ds]?\b", r"\binterest", r"\blearn", r"\bsurpris", r"\bfavou?rite\b")
TOPIC = g(r"\bheat\b", r"\bcit(y|ies)\b", r"\btrees?\b", r"\broofs?\b", r"\bclimate\b", r"\bseminar\b",
          r"\bdiscussion\b", r"\bbecause\b", r"\bair\b", r"\bwater\b", r"\bwaste\b", r"\benergy\b",
          r"\bfood\b", r"\btransport\b", r"\bbikes?\b", r"\brecycl")

PARTS = [
    Part("intro", "暖身：這學期的收穫", 10,
         ["Let's start with something easy. What did you enjoy or learn most in ENV 101 this semester?"],
         [("Full marks: says what they enjoyed or learned AND gives a reason or a detail, in full sentences.",
           [ENJOY, TOPIC], 2)]),
    Part("content", "講義內容（第 6～9 週）", 35, [it.question for it in ITEMS],
         [(it.rubric, it.groups, it.need) for it in ITEMS]),
    Part("opinion", "比較兩個辦法", 35,
         ["Compare two solutions from the course. Which one is better for a big city, and why?"],
         [("Full marks: names TWO solutions (trees/parks, green roofs, cool roofs or pavement, public "
           "transport, solar panels, bike lanes...), compares them (cheaper, faster, more space, more cooling...) AND says which is better "
           "with a reason. Only one solution = at most 2.", [SOLUTIONS, COMPARE, REASON], 3)]),
    Part("followup", "追問", 20, [],
         [("Full marks: answers the examiner's follow-up question directly, with a reason or an example.", [], 0)]),
]

HINT_CARD = [{"heading": f"第 {w} 週 · {UNITS[w].zh}", "text": UNITS[w].summary} for w in WEEKS] + [
    {"heading": "比較的句型", "text": "A is cheaper than B, but B helps more. · On the other hand… · "
                                   "Overall, I think A is better because…"},
]

FINAL = ExamSpec(
    kind="final", zh="期末考", parts=PARTS, hint_card=HINT_CARD,
    frames={"intro": "I enjoyed learning about ___, because ___.",
            "content": "The main problem is that ___. One thing we can do is ___, because ___.",
            "opinion": "___ is cheaper than ___, but ___ cools the city more. Overall, I think ___ is better because ___.",
            "followup": "That's a good point. I think ___, because ___."},
    course_words=["renewable", "fossil fuels", "insulation", "public transport", "carpool", "food miles", "seasonal",
                  "mitigation", "adaptation", "compared with", "on the other hand"])


class Final(ExamScene):
    id = "final"
    icon = "🎓"
    spec = FINAL

    def course_note(self, ctx: ExamContext, total: int) -> str:
        a, b, c = calendar.FINAL_WEIGHTS
        cls, mid = ctx.class_best or 0, ctx.midterm or 0
        course = round(cls * a + mid * b + total * c)
        return (f"📊 {COURSE} 學期總成績 = 上課 {cls} × 30% + 期中考 {mid} × 30% + 期末考 {total} × 40% = "
                f"{course}（{calendar.letter(course)}）")


SCENE = Final()
