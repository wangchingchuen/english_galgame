"""ENV 101 的 10 週課程：每週一個單元（講義、3 個上課問題、考題），第 5、10 週是複習週（期中、期末考）。

- 講義在 handouts/weekNN.md；複習週的講義由前幾個單元的重點（summary）組成
- 上課問題的評分重點給教授看；考題（exam）的評分表和關鍵字組給期中、期末考的評分用
- 這裡只有資料，流程在 scenes/classroom/scene.py、scenes/exam.py
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

HANDOUTS = Path(__file__).with_name("handouts")


def g(*pats):
    return re.compile("|".join(pats), re.I)


@dataclass
class Question:
    text: str
    key_points: str
    hint: str
    section: int


@dataclass
class ExamItem:
    """考試「講義內容」那一段的一題：題目、評分表、關鍵字組、要答到幾組才能滿分。"""
    question: str
    rubric: str
    groups: list
    need: int


@dataclass(eq=False)   # 用 identity 比較：可以當 dataclass 欄位的預設值
class Unit:
    week: int
    title: str                 # 講義標題（英文）
    topic: str                 # 教授開場說的 "Today's topic is …"
    zh: str                    # 選單上的中文主題
    summary: str               # 一句話重點：複習週的講義、考試提示卡
    questions: list
    exam: list = field(default_factory=list)
    review_of: tuple = ()      # 複習週：複習哪幾週
    sections: list = field(default_factory=list)

    @property
    def review(self) -> bool:
        return bool(self.review_of)

    @property
    def handout_title(self) -> str:
        return f"Handout · {self.title}"


def load_sections(week: int) -> list[dict]:
    text = (HANDOUTS / f"week{week:02d}.md").read_text(encoding="utf-8")
    out = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        heading, _, body = block.partition("\n")
        out.append({"heading": heading.strip(), "text": body.strip()})
    return out


# ---------- 考題的關鍵字組 ----------
HEAT_CAUSES = [g(r"\bdark\b", r"\basphalt\b", r"\broads?\b", r"\babsorb", r"\bblack\b", r"\bconcrete\b"),
               g(r"\btrees?\b", r"\bvegetation\b", r"\bplants?\b", r"\bgreen\b", r"\bshade\b", r"\bparks?\b"),
               g(r"\bbuildings?\b", r"\btrap", r"\bwind\b", r"\btall\b"),
               g(r"\bcars?\b", r"air[- ]?condition", r"\bfactor(y|ies)\b", r"waste heat", r"\btraffic\b",
                 r"\bmachines?\b")]
WARMER = g(r"\b(warmer|hotter|higher temperature)\b.*\b(countryside|rural|around|outside|suburbs?|villages?)\b",
           r"\b(countryside|rural|suburbs?)\b.*\b(cooler|colder|lower)\b")
NIGHT = g(r"\brelease", r"\bstored?\b", r"\bslowly\b", r"\bgive (off|back)\b", r"\bkeep (the )?heat\b",
          r"\bhold", r"\bat night\b.*\bheat\b", r"\bheat\b.*\bat night\b")
AIR_SOURCES = g(r"\bcars?\b", r"\btraffic\b", r"\bmotor(bike|cycle)s?\b", r"\bscooters?\b", r"\btrucks?\b",
                r"\bfactor(y|ies)\b", r"\bpower plants?\b", r"\bcoal\b", r"\bdiesel\b", r"\bgasoline\b",
                r"\bconstruction\b", r"\bdust\b", r"\bburn")
AIR_HEALTH = g(r"\basthma\b", r"\blungs?\b", r"\bcough", r"\bheart\b", r"\bbreath", r"\bsick\b", r"\bhealth\b",
               r"\bdisease\b", r"\bchildren\b", r"\belderly\b")
WATER_SURFACE = g(r"\bconcrete\b", r"\basphalt\b", r"\bcover", r"\bcan'?not (go|pass|soak)", r"\bcan'?t (go|pass|soak)",
                  r"\bhard (ground|surfaces?)\b", r"\broads?\b", r"\bsoak", r"\bsoil\b")
WATER_DRAIN = g(r"\bdrains?\b", r"\bblock", r"\bfull\b", r"\boverflow", r"\bruns? (off|over|into)\b", r"\bpipes?\b")
SPONGE = g(r"\brain gardens?\b", r"\bpermeable\b", r"\bpavement\b", r"\bgreen roofs?\b", r"\bwetlands?\b",
           r"\bhold\b", r"\bkeep\b.*\bwater\b", r"\bcollect", r"\binto the ground\b", r"\bslowly\b")
LANDFILL = g(r"\blandfills?\b", r"\bspace\b", r"\bmethane\b", r"\brot", r"\bocean\b", r"\brivers?\b",
             r"\bburn", r"\bpollution\b", r"\bholes? in the ground\b")
REDUCE = g(r"\breduce\b", r"\breuse\b", r"\brecycl", r"\bown (bag|cup|bottle)", r"\bsingle[- ]use\b", r"\bcompost",
           r"\bsort", r"\brepair", r"\bbuy less\b")
FOSSIL = g(r"\bfossil\b", r"\bcoal\b", r"\boil\b", r"\bgas\b", r"\bco2\b", r"\bcarbon\b", r"\bburn")
RENEWABLE = g(r"\bsolar\b", r"\bwind\b", r"\brenewable\b", r"\bsun(light)?\b")
SAVE_ENERGY = g(r"\bled\b", r"\binsulation\b", r"\b26\b", r"\bturn(ing)? off\b", r"\bswitch(ing)? off\b",
                r"\bsave\b", r"\bless (electricity|energy)\b", r"\bair[- ]?condition")
CAR_PROBLEMS = g(r"\btraffic\b", r"\bjams?\b", r"\bnoise\b", r"\bpollution\b", r"\bco2\b", r"\bparking\b",
                 r"\bspace\b", r"\bcarbon\b")
GREEN_TRAVEL = g(r"\bbus(es)?\b", r"\bmrt\b", r"\bmetro\b", r"\btrain\b", r"\bpublic transport\b", r"\bbikes?\b",
                 r"\bcycl", r"\bwalk", r"\byoubike\b", r"\bcarpool", r"\bbike lanes?\b")
FOOD_MILES = g(r"\bfar\b", r"\btravel", r"\bdistance\b", r"\bplanes?\b", r"\btrucks?\b", r"\bfuel\b", r"\bco2\b",
               r"\blocal\b", r"\bseasonal\b", r"\bmiles\b")
FOOD_ACTION = g(r"\bleftovers?\b", r"\bportions?\b", r"\bless meat\b", r"\bvegetarian\b", r"\bbeef\b", r"\blocal\b",
                r"\bseasonal\b", r"\bgardens?\b", r"\bfarm", r"\bwaste\b", r"\bcompost", r"\bvegetables?\b")
MITIGATION = g(r"\bmitigation\b", r"\breduc", r"\bcauses?\b", r"\brenewable\b", r"\bless (co2|carbon|cars?)\b",
               r"\bstop\b")
ADAPTATION = g(r"\badaptation\b", r"\bprepar", r"\bget ready\b", r"\beffects?\b", r"\bprotect", r"\bsea walls?\b",
               r"\bcooling cent", r"\bwarning", r"\bready\b")

# 「你的看法」的方案（全部單元）和理由
SOLUTIONS = g(r"\btrees?\b", r"\bparks?\b", r"green roof", r"\broofs?\b", r"\bwhite\b", r"light[- ]colou?r",
              r"\bpavement\b", r"public transport", r"\bbus(es)?\b", r"\bmetro\b", r"\bmrt\b", r"\bbikes?\b",
              r"\bplants?\b", r"\bgarden", r"\bfountain", r"\bwater\b", r"\bshade\b", r"\bsolar\b", r"\bwind\b",
              r"\bled\b", r"\brecycl", r"\bcompost", r"\breuse\b", r"\bown (bag|cup|bottle)", r"\bdrains?\b",
              r"\brain\w*\b", r"\bpermeable\b", r"\bcarpool", r"\byoubike\b", r"\bwalk", r"\blocal\b",
              r"\bvegetarian\b", r"\bless meat\b", r"\bcooling cent", r"\bwarning", r"\bsea walls?\b",
              r"\binsulation\b", r"\belectric\b", r"\bmasks?\b", r"\bsort")
REASON = g(r"\bbecause\b", r"\bso\b", r"\bsince\b", r"\bthat way\b", r"\breflect", r"\bshade\b", r"\babsorb",
           r"\bcool(er|s|ing)?\b", r"\blower\b", r"\bless\b", r"\bfewer\b", r"\bevaporat", r"\breduce", r"\bsave",
           r"\bcleaner\b", r"\bprotect")


UNITS = {u.week: u for u in [
    Unit(1, "Urban Heat Islands", "urban heat islands", "都市熱島",
         "An urban heat island is a city that is warmer than the countryside, because dark surfaces absorb sunlight, "
         "there are fewer trees, buildings trap heat and machines make waste heat. Trees, green roofs and cool "
         "roofs help.",
         [Question("In your own words, what is an urban heat island?",
                   "A city (urban area) is warmer / hotter than the countryside (rural area) around it. "
                   "That alone is a CORRECT answer. (The night-time difference is extra, never required.)",
                   "Compare the temperature in the city with the area around the city. Section 1 can help.", 1),
          Question("Can you give me two reasons why cities are hotter?",
                   "Any TWO of: dark surfaces like roads/asphalt/roofs absorb sunlight; fewer trees or less "
                   "vegetation (less shade, less evaporation); tall buildings trap warm air and block wind; waste "
                   "heat from cars, air conditioners, factories. One reason only = partial.",
                   "Look at section 2. Think about the color of roads, and about trees.", 2),
          Question("If you could change one thing on our campus to make it cooler, what would you do, and why?",
                   "One solution (trees/parks, green roofs, cool or light-colored roofs or pavement, less car "
                   "traffic, or another sensible idea) AND a reason that explains how it cools (shade, reflects "
                   "sunlight, less waste heat...). A solution without any reason = partial.",
                   "Pick one idea from section 4 and say how it helps to cool the campus.", 4)],
         [ExamItem("Can you explain why cities are often hotter than the countryside? Please give two reasons.",
                   "Full marks: TWO correct reasons from the handout: dark surfaces (asphalt, roofs) absorb "
                   "sunlight; fewer trees / less vegetation (less shade and evaporation); tall buildings trap warm "
                   "air and block wind; waste heat from cars, air conditioners, factories. One reason = at most 2.",
                   HEAT_CAUSES, 2),
          ExamItem("What is an urban heat island, and why is the temperature difference often bigger at night?",
                   "Full marks: (1) a city is warmer than the countryside around it, AND (2) at night roads and "
                   "buildings slowly release the heat they stored during the day. Only one of the two = at most 2.",
                   [WARMER, NIGHT], 2)]),
    Unit(2, "Air Pollution in Cities", "air pollution in cities", "城市的空氣污染",
         "Most city air pollution comes from traffic, factories and power plants. Tiny particles like PM2.5 hurt "
         "our lungs and heart. Public transport, electric buses, clean energy and checking the AQI help.",
         [Question("What is PM2.5, and why is it dangerous?",
                   "Very small particles in the air (smaller than 2.5 micrometers) AND they go deep into the lungs "
                   "/ hurt our health. Only one of the two = partial.",
                   "Section 1 explains the size of these particles and where they go in our body.", 1),
          Question("Where does most air pollution in a city come from? Give two sources.",
                   "Any TWO of: traffic (cars, motorbikes, trucks burning gasoline or diesel); factories; power "
                   "plants burning coal; construction dust; burning garbage or crops. One source = partial.",
                   "Look at section 2. Think about what you see on a busy road.", 2),
          Question("What is one thing a city could do to make its air cleaner, and how would it help?",
                   "One solution (better public transport, bike lanes, electric buses, cleaner energy for power "
                   "plants, trees or green walls...) AND how it helps (fewer cars, less burning, catches dust...). "
                   "A solution without a reason = partial.",
                   "Choose one idea from section 4 and say why it means less pollution.", 4)],
         [ExamItem("Where does air pollution in cities come from, and how does it affect people's health?",
                   "Full marks: (1) a correct source (traffic, factories, power plants, burning, dust), AND (2) a "
                   "health effect (asthma, lung or heart disease, coughing; children and elderly people suffer "
                   "most). Only one of the two = at most 2.", [AIR_SOURCES, AIR_HEALTH], 2)]),
    Unit(3, "Water in the City", "water in the city", "城市的水",
         "Cities flood because concrete and asphalt stop rain from soaking into the ground and drains get full. "
         "Sponge cities use rain gardens, permeable pavement and green roofs to hold water; we can also save water.",
         [Question("Why do city streets flood more easily than the countryside when it rains a lot?",
                   "The ground is covered with concrete/asphalt so water cannot soak into the soil, AND the water "
                   "runs into drains that get full or blocked. Only the first part = partial.",
                   "Section 1 compares soil in the countryside with the ground in a city.", 1),
          Question("What is a sponge city? Can you give one example of how it works?",
                   "A city designed to hold / soak up rainwater instead of sending it away, AND one example (rain "
                   "gardens, permeable pavement, green roofs, wetlands). Only one of the two = partial.",
                   "Look at section 3. Think about what a sponge does with water.", 3),
          Question("What is one thing you could do at home or on campus to use water better, and why?",
                   "One action (collect rainwater, fix leaks, shorter showers, turn off the tap, keep drains "
                   "clean...) AND why it helps (saves water, less flooding...). An action without a reason = partial.",
                   "Choose one idea from section 4 and explain how it helps.", 4)],
         [ExamItem("Why do cities flood, and what is one way a sponge city can help?",
                   "Full marks: (1) concrete/asphalt stop water from soaking into the ground or drains get full, "
                   "AND (2) one sponge-city idea (rain gardens, permeable pavement, green roofs, wetlands, holding "
                   "or collecting rainwater). Only one of the two = at most 2.", [WATER_SURFACE, SPONGE], 2)]),
    Unit(4, "Waste and Recycling", "waste and recycling", "垃圾和回收",
         "Cities make huge amounts of trash, mostly packaging. Landfills take space and release methane, and "
         "plastic reaches the ocean. Reduce, reuse and recycle, and turn food waste into compost.",
         [Question("What problems do landfills cause?",
                   "Any TWO of: they take a lot of space; rotting food waste releases methane (a gas that warms "
                   "the climate); they can pollute the area. One problem = partial.",
                   "Section 2 tells you what happens to food waste in a landfill.", 2),
          Question("What is the difference between reduce, reuse and recycle? Give an example of one.",
                   "Reduce = use/buy less; reuse = use something again; recycle = turn used materials into new "
                   "products. Correct meaning of at least two AND one example = correct; only one meaning or no "
                   "example = partial.",
                   "Look at section 3. Think about your own cup or bottle.", 3),
          Question("How do people in Taiwan deal with food waste, and why is that a good idea?",
                   "They sort food waste and give it to the garbage truck separately, AND a reason (it can become "
                   "compost / fertilizer, less methane in landfills, less trash). Only one of the two = partial.",
                   "Section 4 talks about Taiwan's garbage trucks and compost.", 4)],
         [ExamItem("What problems does city waste cause, and what can people do to make less of it?",
                   "Full marks: (1) one problem (landfills take space, methane, plastic in rivers and the ocean, "
                   "pollution from burning), AND (2) one action (reduce, reuse, recycle, bring your own bag or cup, "
                   "compost, sort trash). Only one of the two = at most 2.", [LANDFILL, REDUCE], 2)]),
    Unit(5, "Review: Weeks 1–4", "a review of weeks one to four, before the midterm", "期中複習",
         "", [], review_of=(1, 2, 3, 4)),
    Unit(6, "Energy in Cities", "energy in cities", "城市的能源",
         "Most city energy still comes from fossil fuels that release CO2. Solar and wind are renewable. Saving "
         "energy with LED bulbs, insulation and the air conditioner at 26 °C is the cheapest way.",
         [Question("Why is burning fossil fuels a problem for the climate?",
                   "Burning coal, oil or gas releases carbon dioxide (CO2), AND CO2 is the main cause of climate "
                   "change / warms the planet. Only one of the two = partial.",
                   "Section 1 names the gas that comes out when we burn fossil fuels.", 1),
          Question("What is renewable energy? Give one example that a city can use.",
                   "Energy from sources that do not run out, AND an example (solar panels on roofs, wind turbines). "
                   "Only one of the two = partial.",
                   "Look at section 2. Think about the sun on the roof.", 2),
          Question("What are two easy ways to save energy in a dorm or a classroom?",
                   "Any TWO of: LED bulbs; turn off lights / computers / AC when not used; set the air conditioner "
                   "to 26 °C; insulation; close windows when the AC is on. One way = partial.",
                   "Section 3 has a list of simple ideas.", 3)],
         [ExamItem("Why do cities need to change where their energy comes from, and what are two ways to do it?",
                   "Full marks: (1) fossil fuels release CO2 / cause climate change, AND (2) renewable energy "
                   "(solar, wind) or saving energy (LED, insulation, AC at 26 °C, turning things off). Only one of "
                   "the two = at most 2.", [FOSSIL, g(RENEWABLE.pattern, SAVE_ENERGY.pattern)], 2)]),
    Unit(7, "Getting Around the City", "transport in cities", "城市的交通",
         "Cars bring traffic jams, pollution, CO2 and parking problems. One bus can replace about 40 cars. "
         "Walking, cycling, bike sharing, carpooling and the 15-minute city mean fewer cars.",
         [Question("What problems do cars cause in a city? Give two.",
                   "Any TWO of: traffic jams; noise; air pollution; CO2; parking takes a lot of space. One problem "
                   "= partial.", "Section 1 lists the problems.", 1),
          Question("What makes public transport work well for people?",
                   "Any TWO of: frequent; cheap; easy to reach from home; fast / does not get stuck in traffic. "
                   "One = partial.", "Look at the last sentence of section 2.", 2),
          Question("What is a 15-minute city, and would you like to live in one? Why?",
                   "People can reach school, work, shops and parks within 15 minutes on foot or by bike, AND an "
                   "opinion with a reason. Only the meaning or only an opinion = partial.",
                   "Section 4 explains the idea. Then think about your own neighborhood.", 4)],
         [ExamItem("What problems do cars cause in cities, and how can people get around without a car?",
                   "Full marks: (1) one problem (traffic jams, noise, pollution, CO2, parking space), AND (2) one "
                   "alternative (bus, MRT/metro, bike, bike sharing, walking, carpooling). Only one of the two = "
                   "at most 2.", [CAR_PROBLEMS, GREEN_TRAVEL], 2)]),
    Unit(8, "Food and the City", "food in the city", "城市的食物",
         "Food that travels far uses more fuel. About one third of food is wasted. Beef needs much more land and "
         "energy than vegetables. Local, seasonal food, less waste and urban farms help.",
         [Question("What are food miles, and why do they matter?",
                   "How far food travels from the farm to the plate, AND long distances use more fuel / make more "
                   "CO2. Only one of the two = partial.", "Section 1 explains the idea.", 1),
          Question("Why is food waste a problem? Give two reasons.",
                   "Any TWO of: it wastes the water, land and energy used to grow it; it releases methane in "
                   "landfills; people go hungry while food is thrown away. One reason = partial.",
                   "Section 2 explains what else is wasted with the food.", 2),
          Question("Would you like to join a rooftop or community garden? Why or why not?",
                   "A clear opinion AND a reason connected to the handout (fresh local food, fewer food miles, cools "
                   "buildings, learning) or a sensible personal reason. Opinion without a reason = partial.",
                   "Section 4 lists some good things about urban farms.", 4)],
         [ExamItem("How does the food we eat affect the climate, and what can a student do about it?",
                   "Full marks: (1) one way food affects the climate (food miles / transport, food waste and "
                   "methane, meat needs more land and energy), AND (2) one action (eat local or seasonal food, "
                   "less meat, less waste, smaller portions, grow food). Only one of the two = at most 2.",
                   [g(FOOD_MILES.pattern, r"\bwaste\b", r"\bmethane\b", r"\bmeat\b", r"\bbeef\b", r"\bland\b"),
                    FOOD_ACTION], 2)]),
    Unit(9, "Preparing for a Changing Climate", "preparing cities for climate change", "準備面對氣候變遷",
         "Climate change brings more heat waves, storms and rising seas. Mitigation reduces the causes; adaptation "
         "prepares for the effects with warnings, cooling centers, sea walls and more trees.",
         [Question("What is the difference between mitigation and adaptation?",
                   "Mitigation = reducing the causes of climate change; adaptation = getting ready for / protecting "
                   "people from the effects. Both correct = correct; only one = partial.",
                   "Section 2 explains both words with examples.", 2),
          Question("How can a city protect people during a heat wave? Give two ways.",
                   "Any TWO of: early warning messages; cooling centers (air-conditioned public places like "
                   "libraries); checking on elderly people; more trees, shade and water. One way = partial.",
                   "Look at section 3.", 3),
          Question("Which climate change problem worries you most for your hometown, and what should it do?",
                   "Names one problem (heat waves, storms, heavy rain, floods, sea level) AND one sensible action. "
                   "Problem without an action = partial.",
                   "Think about section 1 and pick one idea from sections 3 or 4.", 1)],
         [ExamItem("What is the difference between mitigation and adaptation? Give one example of each.",
                   "Full marks: (1) mitigation = reducing the causes (example: renewable energy, fewer cars), AND "
                   "(2) adaptation = preparing for the effects (example: sea walls, cooling centers, warnings). "
                   "Only one of the two = at most 2.", [MITIGATION, ADAPTATION], 2)]),
    Unit(10, "Review: Weeks 6–9", "a review of weeks six to nine, before the final exam", "期末複習",
         "", [], review_of=(6, 7, 8, 9)),
]}

# 複習週的 3 個問題：從要複習的單元各挑一題（最後一個單元不挑，教授說上週才講過）
REVIEW_PICKS = {5: [(1, 1), (2, 1), (3, 1)], 10: [(6, 0), (7, 0), (8, 1)]}
LAST_WEEK = max(UNITS)

for _u in UNITS.values():
    if _u.review:
        _u.questions = [UNITS[w].questions[i] for w, i in REVIEW_PICKS[_u.week]]
        _u.sections = [{"heading": f"Week {w} · {UNITS[w].title}", "text": UNITS[w].summary} for w in _u.review_of]
    else:
        _u.sections = load_sections(_u.week)


def unit_for_week(week: int) -> Unit:
    return UNITS[max(1, min(LAST_WEEK, week))]


def exam_items(weeks) -> list[ExamItem]:
    return [item for w in weeks for item in UNITS[w].exam]


# 教室白板（web/art.js 的 whiteboard）：兩行大標題、四行重點（最後一行是綠色的解決辦法）、右邊的小標籤
BOARDS = {
    1: (["Urban Heat", "Island (UHI)"], ["city > countryside", "asphalt ↑ heat", "trees ↓ heat", "→ green roofs!"], "+3°C"),
    2: (["Air", "Pollution"], ["PM2.5 → lungs", "cars & factories", "AQI: check it!", "→ buses & bikes!"], "PM2.5"),
    3: (["Water in", "the City"], ["concrete: no soak", "drains overflow", "sponge city", "→ rain gardens!"], "FLOOD"),
    4: (["Waste &", "Recycling"], ["landfill → methane", "single-use plastic", "reduce · reuse", "→ compost!"], "♻"),
    5: (["Midterm", "Review"], ["wk 1 heat islands", "wk 2 air", "wk 3 water", "wk 4 waste"], "Fri!"),
    6: (["Energy in", "Cities"], ["fossil fuels → CO2", "solar · wind", "AC at 26°C", "→ LED bulbs!"], "CO2"),
    7: (["Getting", "Around"], ["1 bus = 40 cars", "MRT · YouBike", "15-min city", "→ carpool!"], "🚲"),
    8: (["Food &", "the City"], ["food miles", "1/3 food wasted", "local · seasonal", "→ less meat!"], "🥕"),
    9: (["Climate", "Ready?"], ["heat waves ↑", "mitigation", "adaptation", "→ cooling centers!"], "SOS"),
    10: (["Final", "Review"], ["wk 6 energy", "wk 7 transport", "wk 8 food", "wk 9 adaptation"], "Fri!"),
}


def board(week: int) -> dict:
    title, lines, tag = BOARDS[max(1, min(LAST_WEEK, week))]
    unit = unit_for_week(week)
    sub = ("Why are cities warmer than the countryside?" if unit.week == 1
           else unit.title if unit.review else unit.sections[0]["heading"])
    return {"title": title, "lines": lines, "tag": tag, "slide": f"ENV 101 · {unit.title}", "sub": sub}
