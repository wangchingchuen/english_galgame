"""突發事件：每天早上有機會觸發，細節（症狀、過敏、錢包在哪掉的……）由程式隨機產生。

產生的「情境卡」存在玩家檔案的 event.case：玩家在畫面上看到中文版，NPC 只拿得到它該知道的部分
（醫生不知道玩家對什麼過敏，警察不知道錢包長什麼樣子），要靠玩家用英文講出來。
場景結束時留下「明天早上」的效果（tomorrow），由 new_day() 在隔天套用，例如退回找到的錢、體力上限降低。

想馬上試玩：python -m engine.events [clinic|police]，直接在存檔裡觸發一個事件。
"""
import os
import random
import sys

EVENT_CHANCE = float(os.getenv("EVENT_CHANCE", "0.3"))
KINDS = ("clinic", "police")
SICK_PENALTY = 40  # 生病沒看醫生：隔天體力上限少這麼多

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


# ---------- 事件卡（選單上的紅色橫幅） ----------
def make_event(kind: str, rng: random.Random, money: float = 999) -> dict:
    if kind == "clinic":
        case = make_clinic_case(rng)
        names = "、".join(SYMPTOMS[s][0] for s in case["symptoms"])
        return {"kind": kind, "icon": "🤒", "title": "身體不舒服！",
                "text": f"你{ONSETS[case['onset']][0]}開始{names}。去校園診所看醫生，用英文說清楚你的狀況。",
                "case": case}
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

    missed = data.get("event")
    if missed:  # 昨天的事件沒去處理
        if missed["kind"] == "clinic":
            penalty += SICK_PENALTY
            news.append(f"🤒 生病沒去看醫生，今天還是很不舒服（體力上限 -{SICK_PENALTY}）")
        else:
            news.append("💸 錢包沒去報案，找不回來了")
        data["event"] = None

    data["energy"] = max(10, data["max_energy"] - penalty)
    if not missed and rng.random() < chance:
        data["event"] = make_event(rng.choice(KINDS), rng, data["money"])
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
