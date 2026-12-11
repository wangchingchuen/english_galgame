"""約會地點每週換：湖邊、農夫市集、美術館、水族館輪流，第 10 週回到湖邊看初雪。

- 地點決定：SKILL.md 的場地描述、開場白後半句、選單副標題、背景（`scene` 訊息的 `spot`）、花費
- 季節（天氣）照週數，和地點分開：同一個湖，第 1 週是夏天、第 10 週下初雪
- ignore：這個地點本身的字。玩家在水族館說「aquarium」不算「記得 Hana 週末要去水族館」
"""
import re
from dataclasses import dataclass

from engine import calendar


@dataclass(frozen=True)
class Spot:
    id: str
    name: str          # 英文地名（標題）
    zh: str            # 選單副標題「和 Sofia {zh}」
    price: float       # 兩個人的花費（玩家付）
    buy: str           # 買了什麼（中文，結算和「錢不夠」的提示）
    setting: str       # 場地描述（接在天氣那句後面）
    invite: str        # 開場白後半句
    ignore: str        # 這個地點本身的字（判斷「記得的事」前先拿掉）
    phrases: str       # 句子卡：這個地點可以聊的


SPOTS = {s.id: s for s in [
    Spot("lake", "Silver Lake Park", "去湖邊散步", 8.0, "兩份{treat_zh}",
         "You and the new student are walking by Silver Lake with {treat}.",
         "I got us {treats}. Want to walk by the lake?", r"\blakes?\b|ice ?cream|hot chocolate",
         "The lake is so pretty today. · This ice cream is so good! · Let's sit on that bench."),
    Spot("market", "Saturday Farmers' Market", "逛農夫市集", 10.0, "蘋果酒和兩個點心",
         "You and the new student are walking around the farmers' market downtown, with warm apple cider and "
         "pastries. There are flowers, fruit, honey and a man playing the guitar.",
         "I got us apple cider. Want to look around the market?", r"\bmarkets?\b|cider|pastr",
         "Look at these apples! · Do you want to try this honey? · I love this guitar music."),
    Spot("museum", "City Art Museum", "去美術館", 6.0, "兩張學生票",
         "You and the new student are walking slowly through the city art museum. It is quiet, with big paintings, "
         "old statues and a small cafe at the end.",
         "I got us two student tickets. Shall we go in?", r"\bmuseums?\b|paintings?|statues?|\bart\b",
         "Which painting do you like best? · This one makes me feel calm. · Let's get coffee at the end."),
    Spot("aquarium", "Bay Aquarium", "去水族館", 15.0, "兩張水族館門票",
         "You and the new student are visiting the aquarium downtown. There is a huge blue tank with fish, "
         "jellyfish and sea turtles swimming slowly.",
         "I got us two tickets for the aquarium! Shall we go in?", r"\baquariums?\b|\btanks?\b|jellyfish",
         "Look at that turtle! · The jellyfish are so beautiful. · Which sea animal is your favorite?"),
]}

# 第幾週 → 地點
ROTATION = {1: "lake", 2: "market", 3: "museum", 4: "aquarium", 5: "lake", 6: "market", 7: "museum",
            8: "aquarium", 9: "market", 10: "lake"}

# 季節：第幾週以前 → (天氣, 湖邊的景色, 湖邊買的東西)
SEASONS = [
    (3, "sunny, warm", "People are swimming and having picnics.", "ice cream"),
    (6, "cool, bright", "The trees are red and yellow, and leaves are falling on the path.", "ice cream"),
    (8, "cold, windy", "You both wear scarves.", "hot chocolate"),
    (10, "cold, snowy", "The first snow of the year is falling softly on the lake.", "hot chocolate"),
]
TREATS = {"ice cream": ("two ice creams", "冰淇淋"), "hot chocolate": ("two hot chocolates", "熱可可")}


def clamp(week: int) -> int:
    return max(1, min(calendar.WEEKS, week))


def spot_for_week(week: int) -> Spot:
    return SPOTS[ROTATION[clamp(week)]]


def season(week: int) -> tuple[str, str, str]:
    return next((w, extra, treat) for last, w, extra, treat in SEASONS if clamp(week) <= last)


def fill(text: str, week: int) -> str:
    """湖邊買的東西照季節：夏天冰淇淋、冬天熱可可。"""
    treat = season(week)[2]
    return text.format(treat=treat, treats=TREATS[treat][0], treat_zh=TREATS[treat][1])


def invite(week: int) -> str:
    return fill(spot_for_week(week).invite, week)


def bought(week: int) -> str:
    return fill(spot_for_week(week).buy, week)


def setting(week: int) -> str:
    """SKILL.md 場地描述的第一段：天氣 + 地點（湖邊多一句季節的景色）。"""
    sp, (weather, extra, _) = spot_for_week(week), season(week)
    where = {"lake": "at Silver Lake Park", "market": "downtown", "museum": "in the city",
             "aquarium": "downtown"}[sp.id]
    text = f"It is a {weather} Saturday afternoon {where}. {fill(sp.setting, week)}"
    return f"{text} {extra}" if sp.id == "lake" else text


def strip_spot(text: str, spot: Spot) -> str:
    return re.sub(spot.ignore, " ", text, flags=re.I)
