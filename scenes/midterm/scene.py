"""期中口說考：Professor Novak 問 4 段，獨立的評分 Agent 打分數。框架在 scenes/exam.py，這裡只有題目和評分表。"""
from scenes.exam import (ExamContext, ExamScene, ExamScore, ExamSpec, Part, PartScore, caps, classify,  # noqa: F401
                         g, merge, overall, program_scores, record_turn)

SOLUTIONS = g(r"\btrees?\b", r"\bparks?\b", r"green roof", r"\broofs?\b", r"\bwhite\b", r"light[- ]colou?r",
              r"\bpavement\b", r"public transport", r"\bbus(es)?\b", r"\bmetro\b", r"\bmrt\b", r"\bbikes?\b",
              r"\bplants?\b", r"\bgarden", r"\bfountain", r"\bwater\b", r"\bshade\b")
REASON = g(r"\bbecause\b", r"\bso\b", r"\bsince\b", r"\bthat way\b", r"\breflect", r"\bshade\b", r"\babsorb",
           r"\bcool(er|s|ing)?\b", r"\blower\b", r"\bless (heat|hot|cars?)\b", r"\bevaporat")
CAUSES = [g(r"\bdark\b", r"\basphalt\b", r"\broads?\b", r"\babsorb", r"\bblack\b", r"\bconcrete\b"),
          g(r"\btrees?\b", r"\bvegetation\b", r"\bplants?\b", r"\bgreen\b", r"\bshade\b", r"\bparks?\b"),
          g(r"\bbuildings?\b", r"\btrap", r"\bwind\b", r"\btall\b"),
          g(r"\bcars?\b", r"air[- ]?condition", r"\bfactor(y|ies)\b", r"waste heat", r"\btraffic\b", r"\bmachines?\b")]
WARMER = g(r"\b(warmer|hotter|higher temperature)\b.*\b(countryside|rural|around|outside|suburbs?|villages?)\b",
           r"\b(countryside|rural|suburbs?)\b.*\b(cooler|colder|lower)\b")
NIGHT = g(r"\brelease", r"\bstored?\b", r"\bslowly\b", r"\bgive (off|back)\b", r"\bkeep (the )?heat\b",
          r"\bhold", r"\bat night\b.*\bheat\b", r"\bheat\b.*\bat night\b")

PARTS = [
    Part("intro", "暖身：自我介紹", 10,
         ["Could you please introduce yourself? Tell me where you are from and what you are studying here."],
         [("Full marks: says where they are from AND what they study, in full sentences.",
           [g(r"\bfrom\b", r"\bhometown\b", r"\bborn\b", r"\bgrew up\b"),
            g(r"\bstud(y|ying|ies|ent)\b", r"\bmajor", r"\bexchange\b", r"\bcourse\b")], 2)]),
    Part("content", "講義內容", 35,
         ["Can you explain why cities are often hotter than the countryside? Please give two reasons.",
          "What is an urban heat island, and why is the temperature difference often bigger at night?"],
         [("Full marks: TWO correct reasons from the handout: dark surfaces (asphalt, roofs) absorb sunlight; "
           "fewer trees / less vegetation (less shade and evaporation); tall buildings trap warm air and block "
           "wind; waste heat from cars, air conditioners, factories. One reason = at most 2.", CAUSES, 2),
          ("Full marks: (1) a city is warmer than the countryside around it, AND (2) at night roads and buildings "
           "slowly release the heat they stored during the day. Only one of the two = at most 2.", [WARMER, NIGHT], 2)]),
    Part("opinion", "你的看法", 35,
         ["Which idea from our course would work best to cool down your hometown, and why?"],
         [("Full marks: names one concrete solution (trees/parks, green roofs, cool or light-coloured roofs or "
           "pavement, public transport...) AND explains how it lowers the temperature, ideally with an example "
           "from their hometown. A solution without a reason is at most 2.", [SOLUTIONS, REASON], 2)]),
    Part("followup", "追問", 20, [],
         [("Full marks: answers the examiner's follow-up question directly, with a reason or an example.", [], 0)]),
]

HINT_CARD = [
    {"heading": "城市為什麼比較熱", "text": "dark surfaces absorb sunlight · fewer trees, less shade · "
                                           "tall buildings trap warm air · waste heat from cars and air conditioners"},
    {"heading": "晚上為什麼差更多", "text": "roads and buildings store heat during the day and release it slowly at night"},
    {"heading": "可以怎麼做", "text": "plant trees · green roofs · cool (light-coloured) roofs and pavement · "
                                    "better public transport"},
    {"heading": "好用的句型", "text": "One reason is that… · Another reason is… · I think … would work best "
                                  "because… · For example, in my hometown…"},
]

MIDTERM = ExamSpec(
    kind="midterm", zh="期中考", parts=PARTS, hint_card=HINT_CARD,
    frames={"intro": "I'm from ___ in Taiwan, and I'm an exchange student here. I study ___.",
            "content": "One reason is that ___. Another reason is that ___.",
            "opinion": "I think ___ would work best in my hometown, because ___. For example, ___.",
            "followup": "That's a good question. I think ___, because ___."},
    course_words=["absorb", "vegetation", "waste heat", "reflect", "evaporate", "pavement", "green roof", "rural"])


class Midterm(ExamScene):
    id = "midterm"
    spec = MIDTERM


SCENE = Midterm()
