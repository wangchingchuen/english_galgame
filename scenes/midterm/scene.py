"""期中口說考（第 5 週星期五）：Professor Novak 問 4 段，獨立的評分 Agent 打分數。框架在 scenes/exam.py，這裡只有題目和評分表。
「講義內容」那一段從第 1～4 週的單元抽一題（scenes/classroom/units.py）。"""
from scenes.classroom.units import HEAT_CAUSES as CAUSES  # noqa: F401（舊名稱）
from scenes.classroom.units import REASON, SOLUTIONS, UNITS, WARMER, exam_items  # noqa: F401
from scenes.exam import (ExamContext, ExamScene, ExamScore, ExamSpec, Part, PartScore, caps, classify,  # noqa: F401
                         g, merge, overall, program_scores, record_turn)

WEEKS = (1, 2, 3, 4)
ITEMS = exam_items(WEEKS)   # 第 0 題：城市為什麼比較熱（重播劇本用這題）

PARTS = [
    Part("intro", "暖身：自我介紹", 10,
         ["Could you please introduce yourself? Tell me where you are from and what you are studying here."],
         [("Full marks: says where they are from AND what they study, in full sentences.",
           [g(r"\bfrom\b", r"\bhometown\b", r"\bborn\b", r"\bgrew up\b"),
            g(r"\bstud(y|ying|ies|ent)\b", r"\bmajor", r"\bexchange\b", r"\bcourse\b")], 2)]),
    Part("content", "講義內容（第 1～4 週）", 35, [i.question for i in ITEMS],
         [(i.rubric, i.groups, i.need) for i in ITEMS]),
    Part("opinion", "你的看法", 35,
         ["Which idea from our course would work best to cool down your hometown, and why?",
          "Think about one problem from our course: heat, air pollution, floods or waste. Which idea would help "
          "your hometown most, and why?"],
         [("Full marks: names one concrete solution (trees/parks, green roofs, cool or light-coloured roofs or "
           "pavement, public transport...) AND explains how it lowers the temperature, ideally with an example "
           "from their hometown. A solution without a reason is at most 2.", [SOLUTIONS, REASON], 2),
          ("Full marks: names one problem AND one concrete idea from the course for it (e.g. trees or cool roofs "
           "for heat, public transport or electric buses for air, rain gardens or clean drains for floods, "
           "reducing or recycling for waste) AND explains how it helps, ideally with an example from their "
           "hometown. An idea without a reason is at most 2.", [SOLUTIONS, REASON], 2)]),
    Part("followup", "追問", 20, [],
         [("Full marks: answers the examiner's follow-up question directly, with a reason or an example.", [], 0)]),
]

HINT_CARD = [{"heading": f"第 {w} 週 · {UNITS[w].zh}", "text": UNITS[w].summary} for w in WEEKS] + [
    {"heading": "好用的句型", "text": "One reason is that… · Another reason is… · I think … would work best "
                                  "because… · For example, in my hometown…"},
]

MIDTERM = ExamSpec(
    kind="midterm", zh="期中考", parts=PARTS, hint_card=HINT_CARD,
    frames={"intro": "I'm from ___ in Taiwan, and I'm an exchange student here. I study ___.",
            "content": "One reason is that ___. Another reason is that ___.",
            "opinion": "I think ___ would work best in my hometown, because ___. For example, ___.",
            "followup": "That's a good question. I think ___, because ___."},
    course_words=["absorb", "vegetation", "waste heat", "reflect", "particle", "emissions", "flood", "permeable",
                  "landfill", "single-use", "compost", "recycle"])


class Midterm(ExamScene):
    id = "midterm"
    spec = MIDTERM


SCENE = Midterm()
