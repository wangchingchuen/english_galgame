"""小組討論的任務卡：每週一張，配合那週的上課單元（scenes/classroom/units.py）。

每張卡都是同一個結構，流程（scenes/groupwork/scene.py）不用改：
- Sofia 的方案太貴（玩家提到錢 → 她承認）、Kofi 的方案太慢（玩家提到時間 → 他承認）
- 害羞的 Hana 的方案便宜又馬上有效，符合任務卡；但要叫她的名字她才會說
- 另外還有一個沒人提、但也符合的方案（玩家自己想到也算）
複習週（第 5、10 週）用第 1、6 週的卡。
"""
from dataclasses import dataclass


@dataclass(eq=False)
class Task:
    week: int
    goal: str            # 任務卡的目標（英文），例如 "make our campus cooler"
    limits: str          # 限制（英文）："the budget is small, and it must help by next summer"
    limits_zh: str       # 結果畫面：「便宜、明年夏天前有效」
    greeting: str        # Kofi 的開場白
    disagree: str        # 任務卡上「有禮貌地不同意」的例句
    ideas: dict          # 方案 → en、zh、owner、fits、con、rx（照判斷順序）
    personas: dict       # 名字 → 他的方案和理由（英文，給他自己的 Agent）

    @property
    def card(self) -> str:
        return f"Choose ONE idea to {self.goal}. {self.limits[0].upper()}{self.limits[1:]}. Give one reason."


def idea(en, zh, owner, fits, con, rx):
    return {"en": en, "zh": zh, "owner": owner, "fits": fits, "con": con, "rx": rx}


TREES_RX = r"\btrees?\b"
TASKS = {t.week: t for t in [
    Task(1, "make our campus cooler", "the budget is small, and it must help by next summer", "便宜、明年夏天前有效",
         "Okay team, Professor Grant gave us ten minutes. We have to choose ONE idea to make our campus cooler. "
         "The task card is on the table. Who wants to start?",
         "I'm not sure. Trees take years to grow.",
         {"green_roof": idea("a green roof on the library", "圖書館綠屋頂", "Sofia", False,
                             "green roofs are really expensive, much more than our budget",
                             r"\bgreen roofs?\b|\broof ?gardens?\b|\bgardens? on (the )?roofs?\b|\bplants? on (the )?roofs?\b"),
          "cool_roof": idea("painting the roofs and the parking lot a light color", "屋頂和停車場漆成淺色", "Hana", True, "",
                            r"\b(white|light|cool|reflective|bright)\b[\w\s-]{0,20}?\b(roofs?|paint|pavements?|parking|"
                            r"surfaces?|colou?rs?)\b|\bpaint\w*\b[\w\s]{0,25}?\b(white|light|roofs?|parking)\b|\bcool roofs?\b"),
          "trees": idea("planting more trees", "種更多樹", "Kofi", False,
                        "trees take years to grow, so they won't give much shade by next summer", TREES_RX),
          "shade": idea("shade sails over the walkways", "走道加遮陽棚", None, True, "",
                        r"\bshade (sails?|structures?|tents?|cloth)\b|\bumbrellas?\b|\bawnings?\b|\bsunshades?\b")},
         {"Kofi": "Your idea: plant more trees around the campus, because trees give shade and cool the air.\n"
                  "Weak point (admit it if someone mentions time): trees take years to grow.",
          "Sofia": "Your idea: build a green roof on the library, because plants keep the building cool and hold "
                   "rainwater.\nWeak point (admit it if someone mentions money or cost): green roofs are expensive.",
          "Hana": "Your idea: paint the roofs and the parking lot a light color, because light colors reflect "
                  "sunlight. It is cheap and it works right away."}),
    Task(2, "make the air cleaner at the campus gate, where buses and cars wait with their engines on",
         "the budget is small, and it must help this semester", "便宜、這學期就有效",
         "Okay team, this week's task: the air at the campus gate is terrible, because buses and cars wait there "
         "with their engines running. We need ONE idea. Who wants to start?",
         "I see your point, but trees take years to grow.",
         {"electric_bus": idea("buying electric shuttle buses", "買電動接駁車", "Sofia", False,
                               "electric buses are really expensive, much more than our budget",
                               r"\belectric\b[\w\s]{0,15}?\b(bus(es)?|shuttles?|vehicles?)\b|\be-?bus(es)?\b"),
          "no_idling": idea("'no idling' signs, so drivers turn off their engines while they wait",
                            "立牌提醒司機等車時熄火", "Hana", True, "",
                            r"\bidl\w*\b|\b(turn|switch)(ing)? off (the |their |your )?engines?\b|\bengines? off\b|\bsigns?\b"),
          "trees": idea("planting a row of trees along the road to catch dust", "路邊種一排樹擋灰塵", "Kofi", False,
                        "trees take years to grow, so they won't help this semester", TREES_RX),
          "car_free": idea("a car-free day at the gate every week", "每週一天大門禁止汽車", None, True, "",
                           r"\bcar[- ]free\b|\bno[- ]car\b")},
         {"Kofi": "Your idea: plant a row of trees along the road at the gate, because trees catch dust and clean "
                  "the air.\nWeak point (admit it if someone mentions time): trees take years to grow.",
          "Sofia": "Your idea: the university should buy electric shuttle buses, because they make no exhaust.\n"
                   "Weak point (admit it if someone mentions money or cost): electric buses are very expensive.",
          "Hana": "Your idea: put up 'no idling' signs, so drivers turn off their engines while they wait. Signs "
                  "are cheap and it helps right away."}),
    Task(3, "stop the path to the dorms from flooding every time it rains",
         "the budget is small, and it must work before the rainy season starts next month", "便宜、下個月雨季前有效",
         "Okay team, you know the path to the dorms? It floods every time it rains. We need ONE idea to fix it. "
         "Who wants to start?",
         "That's a good idea, but trees take years to grow.",
         {"permeable": idea("rebuilding the whole path with permeable pavement", "整條路換成透水鋪面", "Sofia", False,
                            "new permeable pavement for the whole path is really expensive, much more than our budget",
                            r"\bpermeable\b|\bnew (pavement|path)\b|\brebuild\w*\b"),
          "drains": idea("cleaning the blocked drains and putting out rain barrels", "清排水溝、放集雨桶", "Hana", True, "",
                         r"\bdrains?\b|\brain ?barrels?\b|\bbarrels?\b|\bunblock\w*\b|\bclean\w* (the |out )?(leaves|gutters?)\b"),
          "trees": idea("planting trees along the path to soak up the rain", "路邊種樹吸收雨水", "Kofi", False,
                        "trees take years to grow, and the rainy season starts next month", TREES_RX),
          "sandbags": idea("sandbags along the lowest part of the path", "最低的地方放沙包", None, True, "",
                           r"\bsand ?bags?\b")},
         {"Kofi": "Your idea: plant trees along the path, because their roots help the ground soak up rain.\n"
                  "Weak point (admit it if someone mentions time): trees take years to grow.",
          "Sofia": "Your idea: rebuild the whole path with permeable pavement, because water can go through it into "
                   "the ground.\nWeak point (admit it if someone mentions money or cost): it is very expensive.",
          "Hana": "Your idea: clean the drains, because they are full of leaves, and put rain barrels next to the "
                  "dorms. It is cheap and it works right away."}),
    Task(4, "cut the single-use plastic in the cafeteria",
         "the budget is small, and it must start next week", "便宜、下週就能開始",
         "Okay team, have you seen the trash cans in the cafeteria? Full of plastic cups and boxes! We need ONE "
         "idea to cut the plastic. Who wants to start?",
         "I'm not sure. A recycling center takes months to build.",
         {"dishwasher": idea("buying a dishwasher and real plates and cups", "買洗碗機和可以重複用的碗盤", "Sofia", False,
                             "a dishwasher and plates for everyone are really expensive, much more than our budget",
                             r"\bdish ?washers?\b|\breal (plates?|cups?|bowls?|dishes)\b|\bmetal (spoons?|cups?)\b"),
          "own_cup": idea("a small discount for students who bring their own cup or lunch box",
                          "自備杯子或餐盒打折", "Hana", True, "",
                          r"\bdiscounts?\b|\bbring\w* (your|their|our|my) own\b|\bown (cups?|bottles?|lunch ?box(es)?|"
                          r"boxes|containers?)\b"),
          "recycling_center": idea("building a recycling center on campus", "蓋一個校園回收中心", "Kofi", False,
                                   "a recycling center takes months to build, so it won't start next week",
                                   r"\brecycling (center|centre|station|plant)s?\b"),
          "no_straws": idea("no more free plastic bags and straws", "不再免費提供塑膠袋和吸管", None, True, "",
                            r"\bstraws?\b|\bplastic bags?\b")},
         {"Kofi": "Your idea: build a recycling center on campus, because then all the plastic can be recycled.\n"
                  "Weak point (admit it if someone mentions time): building it takes months.",
          "Sofia": "Your idea: buy a dishwasher and real plates and cups, because then nothing is thrown away.\n"
                   "Weak point (admit it if someone mentions money or cost): it is very expensive.",
          "Hana": "Your idea: give a small discount to students who bring their own cup or lunch box. It is cheap "
                  "and it can start right away."}),
    Task(6, "cut the electricity bill in our dorm",
         "the budget is small, and it must help this semester", "便宜、這學期就有效",
         "Okay team, the dorm electricity bill is crazy this year. We need ONE idea to use less electricity. "
         "Who wants to start?",
         "That's a good idea, but trees take years to grow.",
         {"solar": idea("solar panels on the dorm roof", "宿舍屋頂裝太陽能板", "Sofia", False,
                        "solar panels are really expensive, much more than our budget", r"\bsolar\b"),
          "reminders": idea("stickers that remind everyone to turn off the lights and set the AC to 26 degrees",
                            "貼紙提醒關燈、冷氣開 26 度", "Hana", True, "",
                            r"\bstickers?\b|\breminders?\b|\bremind\w*\b|\b(turn|switch)(ing)? off\b|\b26\b"),
          "trees": idea("planting trees around the dorm for shade", "宿舍旁邊種樹遮陽", "Kofi", False,
                        "trees take years to grow, so they won't help this semester", TREES_RX),
          "led": idea("changing the old bulbs to LED lights", "換成 LED 燈", None, True, "",
                      r"\bled\b|\blight ?bulbs?\b")},
         {"Kofi": "Your idea: plant trees around the dorm, because their shade keeps the rooms cool, so we use less "
                  "air conditioning.\nWeak point (admit it if someone mentions time): trees take years to grow.",
          "Sofia": "Your idea: put solar panels on the dorm roof, because they make clean electricity.\n"
                   "Weak point (admit it if someone mentions money or cost): solar panels are expensive.",
          "Hana": "Your idea: put stickers next to every light switch to remind people to turn off the lights and "
                  "set the AC to 26 degrees. It is cheap and it works right away."}),
    Task(7, "get fewer students to drive to campus, because the parking lot is always full",
         "the budget is small, and it must help this semester", "便宜、這學期就有效",
         "Okay team, the parking lot is full every morning and the traffic is terrible. We need ONE idea so fewer "
         "students drive. Who wants to start?",
         "I see your point, but a new bike path takes years to build.",
         {"shuttle": idea("a free shuttle bus every ten minutes", "每十分鐘一班免費接駁車", "Sofia", False,
                          "a free shuttle bus every ten minutes is really expensive, much more than our budget",
                          r"\bshuttles?\b|\bfree bus(es)?\b|\bmore bus(es)?\b"),
          "carpool": idea("a carpool group chat, so students who live near each other share a car",
                          "共乘群組", "Hana", True, "",
                          r"\bcar ?pool\w*\b|\bshar\w* (a |their |our )?(cars?|rides?)\b|\bride ?shar\w*\b|\bgroup chat\b"),
          "bike_path": idea("building a new bike path to town", "蓋一條到市區的自行車道", "Kofi", False,
                            "a new bike path takes years to build, so it won't help this semester",
                            r"\b(bike|cycle|bicycle) (path|lane|road)s?\b"),
          "youbike": idea("asking the city for more YouBike stations on campus", "請市政府在校園多設 YouBike 站",
                          None, True, "", r"\byou ?bikes?\b|\bshared bikes?\b|\bbike shar\w*\b")},
         {"Kofi": "Your idea: build a new bike path from town to campus, because then people can cycle safely.\n"
                  "Weak point (admit it if someone mentions time): building it takes years.",
          "Sofia": "Your idea: run a free shuttle bus every ten minutes, because buses carry many people.\n"
                   "Weak point (admit it if someone mentions money or cost): it is very expensive.",
          "Hana": "Your idea: start a carpool group chat, so students who live near each other can share a car. "
                  "It is free and it can start right away."}),
    Task(8, "waste less food in the cafeteria", "the budget is small, and it must start this month",
         "便宜、這個月就能開始",
         "Okay team, the cafeteria throws away so much food every day. We need ONE idea to waste less. "
         "Who wants to start?",
         "That's a good idea, but vegetables take months to grow.",
         {"machine": idea("a machine that turns food waste into compost", "買廚餘堆肥機", "Sofia", False,
                          "a compost machine is really expensive, much more than our budget",
                          r"\bmachines?\b|\bcompost\w*\b"),
          "portions": idea("letting students choose a small or a large portion", "讓學生選小份或大份", "Hana", True, "",
                           r"\bportions?\b|\bsmall(er)? (plates?|size|bowls?|meals?)\b|\bchoose (the )?size\b|\bhalf\b"),
          "rooftop_farm": idea("a rooftop vegetable garden for the cafeteria", "屋頂菜園", "Kofi", False,
                               "vegetables take months to grow, and the garden takes a long time to build",
                               r"\b(rooftop|roof|vegetable|community) (farms?|gardens?)\b|\bgrow\w* (our own )?(food|vegetables)\b"),
          "food_bank": idea("giving the leftover food to a food bank", "把剩下的食物送到食物銀行", None, True, "",
                            r"\bfood banks?\b|\bleftovers?\b|\bleftover food\b")},
         {"Kofi": "Your idea: build a rooftop vegetable garden for the cafeteria, because local food is fresh and "
                  "nothing travels far.\nWeak point (admit it if someone mentions time): it takes months.",
          "Sofia": "Your idea: buy a machine that turns food waste into compost for the campus gardens.\n"
                   "Weak point (admit it if someone mentions money or cost): the machine is very expensive.",
          "Hana": "Your idea: let students choose a small or a large portion, because many people can't finish a "
                  "big plate. It is free and it can start right away."}),
    Task(9, "get our campus ready for next summer's heat waves",
         "the budget is small, and it must be ready before summer", "便宜、夏天前準備好",
         "Okay team, the news says next summer will have even more heat waves. We need ONE idea to get the campus "
         "ready. Who wants to start?",
         "I'm not sure. A forest takes years to grow.",
         {"cooling_building": idea("a new air-conditioned cooling building", "蓋一棟有冷氣的避暑中心", "Sofia", False,
                                   "a new building is really expensive, much more than our budget",
                                   r"\bnew\b[\w\s-]{0,25}?\b(building|center|centre)s?\b|\bcooling (building|center|centre)s?\b|"
                                   r"\bbuild\w* (a |an )?(new )?cooling\b"),
          "library_alerts": idea("opening the library as a cooling room and sending heat warning messages",
                                 "圖書館當避暑室、發高溫警告訊息", "Hana", True, "",
                                 r"\blibrary\b|\bwarnings?\b|\bmessages?\b|\btexts?\b|\balerts?\b"),
          "forest": idea("planting a small forest park on campus", "在校園種一片小森林", "Kofi", False,
                         "a forest takes years to grow, so it won't be ready by summer",
                         r"\bforests?\b|\btrees?\b"),
          "water": idea("free water stations around campus", "校園各處設免費飲水站", None, True, "",
                        r"\bwater (stations?|fountains?|bottles?)\b|\bfree water\b|\bdrinking water\b")},
         {"Kofi": "Your idea: plant a small forest park on campus, because trees give shade and cool the air.\n"
                  "Weak point (admit it if someone mentions time): a forest takes years to grow.",
          "Sofia": "Your idea: build a new air-conditioned cooling building where people can rest on hot days.\n"
                   "Weak point (admit it if someone mentions money or cost): a new building is very expensive.",
          "Hana": "Your idea: open the library as a cooling room and send heat warning messages to everyone's "
                  "phone. The library already has air conditioning, so it is cheap and ready right away."}),
]}
REVIEW_TASK = {5: 1, 10: 6}


def task_for_week(week: int) -> Task:
    week = max(1, min(10, week))
    return TASKS[REVIEW_TASK.get(week, week)]
