"""突發事件：每天早上有機會觸發，細節（症狀、過敏、錢包在哪掉的……）由程式隨機產生。

產生的「情境卡」存在玩家檔案的 event.case：玩家在畫面上看到中文版，NPC 只拿得到它該知道的部分
（醫生不知道玩家對什麼過敏，警察不知道錢包長什麼樣子），要靠玩家用英文講出來。
場景結束時留下「明天早上」的效果（tomorrow），由 new_day() 在隔天套用，例如退回找到的錢、體力上限降低。

想馬上試玩：python -m engine.events [clinic|police|phone|dorm]，直接在存檔裡觸發一個事件。
"""
import os
import random
import sys

EVENT_CHANCE = float(os.getenv("EVENT_CHANCE", "0.2"))   # 學期模擬：0.3 時 70 天有 27 次，太多了
KINDS = ("clinic", "police", "phone", "dorm")
SICK_PENALTY = 40  # 生病沒看醫生：隔天體力上限少這麼多
DORM_PENALTY = 20  # 漏水沒報修 / 插座附近漏水沒講：隔天體力少這麼多
LIVING_COST = float(os.getenv("LIVING_COST", "35"))  # 每週一早上扣的生活費（餐費和手機月租）
HUNGRY_PENALTY = 15  # 生活費不夠：這週吃泡麵，那天體力少這麼多


def living_cost(data: dict) -> tuple[list[str], int]:
    """星期一早上（第 2 週起）扣生活費。錢不夠：扣到 0，那天體力少一點。回傳（消息, 體力懲罰）。"""
    from engine import calendar
    day = data["day"]
    if day <= 1 or calendar.weekday(day) != 0 or LIVING_COST <= 0:
        return [], 0
    have = data["money"]
    if have >= LIVING_COST:
        data["money"] = round(have - LIVING_COST, 2)
        return [f"🏠 扣了這週的生活費（餐費、手機）${LIVING_COST:.0f}"], 0
    data["money"] = 0.0
    return [f"🍜 生活費不夠（要 ${LIVING_COST:.0f}，只有 ${have:.2f}），這週只能吃泡麵（體力 -{HUNGRY_PENALTY}）"], \
        HUNGRY_PENALTY


def repay_loan(data: dict) -> list[str]:
    """星期一早上（扣完生活費之後）還學生事務處的借款：每週 $15，錢不夠就還現在有的。"""
    from engine import calendar
    from scenes.loan.scene import REPAY
    loan = data.get("loan")
    if not loan or calendar.weekday(data["day"]) != 0:
        return []
    pay = round(min(loan["owed"], REPAY, max(0.0, data["money"])), 2)
    if pay <= 0:
        return [f"💳 這週沒錢還借款（還欠 ${loan['owed']:.0f}）"]
    data["money"] = round(data["money"] - pay, 2)
    loan["owed"] = round(loan["owed"] - pay, 2)
    if loan["owed"] <= 0:
        data["loan"] = None
        return [f"💳 還了學生事務處 ${pay:.0f}，借款還清了！"]
    return [f"💳 還了學生事務處 ${pay:.0f}（還欠 ${loan['owed']:.0f}）"]


def next_bill(data: dict) -> dict:
    """給選單：下一次扣生活費是幾天後。"""
    from engine import calendar
    wd = calendar.weekday(data["day"])
    return {"amount": LIVING_COST, "in_days": 7 - wd, "short": data["money"] < LIVING_COST}

# ---------- 看醫生 ----------
# 症狀 id → (中文, 玩家可能用的英文關鍵字)。醫生記下的症狀用關鍵字比對，判斷玩家有沒有講清楚
SYMPTOMS = {
    "fever": ("發燒", ["fever", "temperature", "feverish", "chills"]),
    "headache": ("頭痛", ["headache", "head hurt", "head ache", "head is", "my head", "head pain"]),
    "sore_throat": ("喉嚨痛", ["throat"]),
    "cough": ("咳嗽", ["cough"]),
    "body_aches": ("全身痠痛", ["body ache", "body hurt", "body pain", "muscle", "all over", "whole body",
                            "body is sore", "sore body", "aching"]),
    "swollen_neck": ("脖子兩邊腫腫的", ["swollen", "swelling", "lump", "gland", "neck"]),
    "stomachache": ("肚子痛", ["stomach", "belly", "tummy", "abdom"]),
    "diarrhea": ("拉肚子", ["diarrh", "loose", "bathroom", "toilet", "the runs"]),
    "vomiting": ("想吐、吐了兩次", ["vomit", "threw up", "throw up", "throwing up", "nause", "puk"]),
}

ILLNESSES = {
    "flu": {"zh": "流感", "symptoms": ["fever", "headache", "cough", "body_aches", "sore_throat"],
            "temp": 38.6, "conflict": "ibuprofen",
            "exam": "Temperature 38.6 °C. Throat a little red, lungs clear. This looks like the flu (a virus)."},
    "strep": {"zh": "鏈球菌喉炎", "symptoms": ["sore_throat", "fever", "swollen_neck", "headache"],
              "temp": 38.9, "conflict": "penicillin",
              "exam": "Temperature 38.9 °C. Throat very red with white spots, swollen glands in the neck. "
                      "This looks like strep throat (a bacterial infection)."},
    "food": {"zh": "食物中毒", "symptoms": ["stomachache", "diarrhea", "vomiting", "fever"],
             "temp": 37.8, "conflict": None,
             "exam": "Temperature 37.8 °C. The stomach is sore when pressed, a bit dehydrated. "
                     "This looks like food poisoning."},
}

ONSETS = [  # (中文, 英文, 關鍵字)
    ("昨天晚上", "last night", ["last night", "yesterday night", "yesterday evening", "night"]),
    ("昨天早上", "yesterday morning", ["yesterday morning", "yesterday"]),
    ("兩天前", "two days ago", ["two days", "2 days", "day before yesterday"]),
    ("今天早上起床的時候", "this morning", ["this morning", "today", "woke up"]),
]

ALLERGY_ZH = {"penicillin": "盤尼西林（penicillin，一種抗生素）", "ibuprofen": "布洛芬（ibuprofen，一種止痛退燒藥）"}


def make_clinic_case(rng: random.Random) -> dict:
    illness = rng.choice(list(ILLNESSES))
    ill = ILLNESSES[illness]
    symptoms = ill["symptoms"][:2] + rng.sample(ill["symptoms"][2:], 1)  # 前兩個是最典型的
    # 六成機率對「這個病的標準用藥」過敏：玩家沒講清楚就會被開到會過敏的藥
    if ill["conflict"] and rng.random() < 0.6:
        allergy = ill["conflict"]
    else:
        allergy = rng.choice(["none", "none", "penicillin" if illness == "food" else "none"])
    onset = rng.randrange(len(ONSETS))
    return {"illness": illness, "symptoms": symptoms, "onset": onset, "allergy": allergy}


# ---------- 錢包掉了 ----------
LOCATIONS = [  # (中文, 英文, 關鍵字)
    ("圖書館三樓的自習區", "the library", ["library"]),
    ("學生餐廳", "the cafeteria", ["cafeteria", "dining", "canteen", "food court"]),
    ("體育館的更衣室", "the gym", ["gym", "locker", "sports"]),
    ("校門口的公車站", "the bus stop", ["bus"]),
    ("校園書店", "the campus bookstore", ["book"]),
]
TIMES = [  # (中文, 關鍵字組：每一組都要有一個出現)
    ("昨天晚上 9 點左右", [["9", "nine"], ["night", "pm", "p.m", "evening"]]),
    ("昨天下午 3 點左右", [["3", "three"], ["afternoon", "pm", "p.m"]]),
    ("昨天中午 12 點左右", [["12", "twelve", "noon", "lunch", "midday"]]),
    ("今天早上 8 點左右", [["8", "eight"], ["morning", "am", "a.m"]]),
]
COLORS = [("咖啡色", "brown"), ("黑色", "black"), ("紅色", "red"), ("深藍色", "blue"), ("綠色", "green")]
FEATURES = [  # (中文, 關鍵字)
    ("皮革做的", ["leather"]),
    ("帆布做的，有拉鍊", ["canvas", "cloth", "fabric", "zip"]),
    ("上面掛著一個貓咪鑰匙圈", ["cat", "keychain", "key chain", "key ring"]),
]
CASH = [20, 30, 40, 45, 50, 60]
NUMBER_WORDS = {20: "twenty", 30: "thirty", 40: "forty", 45: "forty-five", 50: "fifty", 60: "sixty"}
DIGIT_WORDS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
               "six": "6", "seven": "7", "eight": "8", "nine": "9"}


def make_police_case(rng: random.Random, money: float = 999) -> dict:
    cash = min(rng.choice(CASH), max(0, int(money)))
    return {"location": rng.randrange(len(LOCATIONS)), "time": rng.randrange(len(TIMES)),
            "color": rng.randrange(len(COLORS)), "feature": rng.randrange(len(FEATURES)),
            "cash": cash, "phone": f"555-01{rng.randrange(10, 100)}"}


# ---------- 手機壞了 ----------
# 問題 id → (中文, 怎麼壞的, 玩家可能用的英文關鍵字, 一般價, 快速價)
PHONE_PROBLEMS = {
    "screen": ("螢幕摔裂了", "昨天在樓梯上手機掉到地上，螢幕裂了，下半部按了沒反應",
               ["screen", "crack", "glass", "touch", "broken screen", "shatter", "dropped it on"], 89, 129),
    "battery": ("充不進電", "這幾天一下就沒電，昨晚開始插著充電器也充不進去",
                ["battery", "charg", "power", "dies", "dead", "turns off", "plug"], 49, 79),
    "water": ("泡到水", "今天早上手機掉進洗手台的水裡，撈起來之後就開不了機",
              ["water", "wet", "sink", "toilet", "liquid", "fell in", "dropped it in", "rain"], 99, 149),
}
PHONE_NEEDS = {  # 玩家的狀況 → 應該選的方案
    "tomorrow": ("明天早上要用手機收銀行的簡訊驗證碼，今天一定要修好", "express"),
    "budget": ("這個月錢不多，不急，越便宜越好", "standard"),
}


def make_phone_case(rng: random.Random) -> dict:
    return {"problem": rng.choice(list(PHONE_PROBLEMS)), "need": rng.choice(list(PHONE_NEEDS)),
            "model": rng.choice(["Pixel 7", "iPhone 13", "Galaxy S22"])}


# ---------- 宿舍漏水 ----------
LEAK_PLACES = [  # (中文, 英文, 關鍵字)
    ("浴室天花板", "the bathroom ceiling", ["ceiling", "roof", "above", "upstairs"]),
    ("廚房水槽下面的水管", "the pipe under the kitchen sink", ["sink", "pipe", "under", "tap", "faucet"]),
    ("窗戶旁邊的牆壁", "the wall next to the window", ["window", "wall"]),
]
LEAK_LEVELS = [  # (中文, 英文, 關鍵字)
    ("一滴一滴慢慢滴", "a slow drip", ["drip", "slow", "little", "a bit", "small", "drop"]),
    ("水一直流，地板已經積水", "a lot of water, the floor is wet", ["a lot", "lots", "flood", "fast", "pouring",
                                                            "floor is wet", "wet floor", "puddle", "everywhere",
                                                            "running", "big", "much", "many"]),
]
LEAK_DAMAGE = [  # (中文, 英文, 關鍵字, 宿舍賠多少)
    ("沒有東西弄濕", "nothing", [], 0),
    ("書桌上的課本泡濕了", "textbooks", ["book", "textbook"], 25),
    ("地毯濕掉了", "the rug", ["rug", "carpet", "mat"], 30),
    ("筆電被滴到，開不了機", "the laptop", ["laptop", "computer", "notebook"], 60),
]
DORM_HALLS = ["Maple Hall", "Cedar Hall", "Birch Hall"]


def make_dorm_case(rng: random.Random) -> dict:
    return {"hall": rng.randrange(len(DORM_HALLS)), "room": f"{rng.randint(1, 4)}{rng.randint(0, 2)}{rng.randint(1, 9)}",
            "place": rng.randrange(len(LEAK_PLACES)), "level": rng.randrange(len(LEAK_LEVELS)),
            "damage": rng.randrange(len(LEAK_DAMAGE)), "outlet": rng.random() < 0.5}


# ---------- 事件卡（選單上的紅色橫幅） ----------
def make_event(kind: str, rng: random.Random, money: float = 999) -> dict:
    if kind == "clinic":
        case = make_clinic_case(rng)
        names = "、".join(SYMPTOMS[s][0] for s in case["symptoms"])
        return {"kind": kind, "icon": "🤒", "title": "身體不舒服！",
                "text": f"你{ONSETS[case['onset']][0]}開始{names}。去校園診所看醫生，用英文說清楚你的狀況。",
                "case": case}
    if kind == "phone":
        case = make_phone_case(rng)
        return {"kind": kind, "icon": "📱", "title": "手機壞了！",
                "text": f"你的手機{PHONE_PROBLEMS[case['problem']][0]}。去校園旁邊的 FixIt 手機維修店，"
                        "用英文說清楚狀況、選一個適合你的維修方案。", "case": case}
    if kind == "dorm":
        case = make_dorm_case(rng)
        return {"kind": kind, "icon": "💧", "title": "宿舍漏水了！",
                "text": f"早上醒來發現房間的{LEAK_PLACES[case['place']][0]}在漏水。打電話給宿舍維修，"
                        "說清楚房號、哪裡漏水、有多嚴重。", "case": case}
    case = make_police_case(rng, money)
    return {"kind": kind, "icon": "🚨", "title": "錢包不見了！",
            "text": f"早上發現錢包不見了，裡面有 ${case['cash']}。去 Campus Safety Office 報案，"
                    "報案單寫得越正確，越有機會找回來。", "case": case}


def new_day(data: dict, rng: random.Random, chance: float = EVENT_CHANCE) -> list[str]:
    """進入新的一天：套用昨天留下的效果、處理沒去處理的事件、擲骰決定今天有沒有突發事件。回傳早上的消息。"""
    news, penalty = [], 0
    for t in data.get("tomorrow", []):
        data["money"] = round(data["money"] + t.get("money", 0), 2)
        penalty += t.get("energy_penalty", 0)
        if t.get("note"):
            news.append(t["note"])
    data["tomorrow"] = []
    bill, hungry = living_cost(data)
    news += bill + repay_loan(data)
    penalty += hungry
    if hungry:
        news.append("💡 錢不夠的時候：打工可以加班，或去學生事務處申請緊急借款")

    missed = data.get("event")
    if missed:  # 昨天的事件沒去處理
        if missed["kind"] == "clinic":
            penalty += SICK_PENALTY
            news.append(f"🤒 生病沒去看醫生，今天還是很不舒服（體力上限 -{SICK_PENALTY}）")
        elif missed["kind"] == "phone":
            news.append("📵 手機還是壞的，什麼事都很不方便")
        elif missed["kind"] == "dorm":
            penalty += DORM_PENALTY
            news.append(f"💧 漏水沒有報修，昨晚睡不好（體力 -{DORM_PENALTY}）")
        else:
            news.append("💸 錢包沒去報案，找不回來了")
        data["event"] = None

    data["energy"] = max(10, data["max_energy"] - penalty)
    if not missed and rng.random() < chance:
        kinds = [k for k in KINDS if k != data.get("last_event")] or list(KINDS)   # 不要連續兩次一樣的
        data["event"] = make_event(rng.choice(kinds), rng, data["money"])
        data["last_event"] = data["event"]["kind"]
        if data["event"]["kind"] == "police":
            data["money"] = round(data["money"] - data["event"]["case"]["cash"], 2)
        news.append(f"{data['event']['icon']} {data['event']['title']}")
    return news


if __name__ == "__main__":
    from engine.profile import Profile
    kind = sys.argv[1] if len(sys.argv) > 1 else "clinic"
    if kind not in KINDS:
        sys.exit(f"用法：python -m engine.events [{'|'.join(KINDS)}]")
    p = Profile()
    p.trigger_event(kind)
    print(f"已觸發：{p.data['event']['title']} {p.data['event']['text']}")
