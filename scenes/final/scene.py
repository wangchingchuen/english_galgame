"""期末口說考：同一位考官 Professor Novak、同一套框架（scenes/exam.py），題目比期中考難：
要把整個主題講清楚（是什麼、原因、問題）、比較兩個解決辦法，最後追問。"""
from engine import calendar
from scenes.exam import ExamContext, ExamScene, ExamSpec, Part, g
from scenes.midterm.scene import CAUSES, REASON, SOLUTIONS, WARMER

COURSE = calendar.COURSE

PROBLEMS = g(r"\belectricity\b", r"\bair[- ]?condition", r"\bpollution\b", r"\bheat ?waves?\b", r"\belderly\b",
             r"\bold people\b", r"\bhealth\b", r"\bdangerous\b", r"\bsick\b", r"\benergy\b", r"\bpower\b")
CAUSE_ANY = g(*[c.pattern for c in CAUSES])
AT_RISK = g(r"\belderly\b", r"\bold (people|person)", r"\bhealth problems?\b", r"\bsick\b", r"\bchildren\b",
            r"\bbab(y|ies)\b", r"\bpoor\b", r"\bworkers?\b")
HOTTER = g(r"\bhotter\b", r"\bwarmer\b", r"\bheat island\b", r"\bhigher temperature", r"\bat night\b")
COMPARE = g(r"\bbetter\b", r"\bcheaper\b", r"\bmore\b", r"\bless\b", r"\bthan\b", r"\bbut\b", r"\bwhile\b",
            r"\bhowever\b", r"\bcompared?\b", r"\bon the other hand\b")
ENJOY = g(r"\benjoy", r"\blike[ds]?\b", r"\binterest", r"\blearn", r"\bsurpris", r"\bfavou?rite\b")
TOPIC = g(r"\bheat\b", r"\bcit(y|ies)\b", r"\btrees?\b", r"\broofs?\b", r"\bclimate\b", r"\bseminar\b",
          r"\bdiscussion\b", r"\bbecause\b")

PARTS = [
    Part("intro", "暖身：這學期的收穫", 10,
         ["Let's start with something easy. What did you enjoy or learn most in ENV 101 this semester?"],
         [("Full marks: says what they enjoyed or learned AND gives a reason or a detail, in full sentences.",
           [ENJOY, TOPIC], 2)]),
    Part("content", "講清楚整個主題", 35,
         ["Imagine a friend has never heard of an urban heat island. Explain what it is, one cause, and one "
          "problem it creates.",
          "Why are heat waves more dangerous in cities, and who is most at risk?"],
         [("Full marks: (1) a city is warmer than the countryside around it, (2) one correct cause (dark "
           "surfaces absorb sunlight, fewer trees, buildings trap heat, waste heat), AND (3) one problem (more "
           "electricity for air conditioning, air pollution, dangerous heat waves for elderly or sick people). "
           "Two of the three = at most 2.", [WARMER, CAUSE_ANY, PROBLEMS], 3),
          ("Full marks: (1) cities are hotter, especially at night (heat island), AND (2) names who is most at "
           "risk (elderly people, people with health problems, children). One of the two = at most 2.",
           [HOTTER, AT_RISK], 2)]),
    Part("opinion", "比較兩個辦法", 35,
         ["Compare two solutions from the course. Which one is better for a big city, and why?"],
         [("Full marks: names TWO solutions (trees/parks, green roofs, cool roofs or pavement, public "
           "transport...), compares them (cheaper, faster, more space, more cooling...) AND says which is better "
           "with a reason. Only one solution = at most 2.", [SOLUTIONS, COMPARE, REASON], 3)]),
    Part("followup", "追問", 20, [],
         [("Full marks: answers the examiner's follow-up question directly, with a reason or an example.", [], 0)]),
]

HINT_CARD = [
    {"heading": "一句話說清楚", "text": "An urban heat island is a city that is warmer than the countryside around it."},
    {"heading": "原因和問題", "text": "dark surfaces absorb sunlight · fewer trees · waste heat → more air "
                                    "conditioning, more pollution, dangerous heat waves for elderly people"},
    {"heading": "比較的句型", "text": "A is cheaper than B, but B cools the city more. · On the other hand… · "
                                   "Overall, I think A is better because…"},
]

FINAL = ExamSpec(
    kind="final", zh="期末考", parts=PARTS, hint_card=HINT_CARD,
    frames={"intro": "I enjoyed learning about ___, because ___.",
            "content": "An urban heat island is ___. One cause is ___. One problem is that ___.",
            "opinion": "___ is cheaper than ___, but ___ cools the city more. Overall, I think ___ is better because ___.",
            "followup": "That's a good point. I think ___, because ___."},
    course_words=["urban heat island", "heat wave", "elderly", "electricity", "compared with", "on the other hand",
                  "cool roof", "public transport"])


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
