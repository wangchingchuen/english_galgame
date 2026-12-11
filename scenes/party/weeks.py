"""派對每週不一樣：主題（場地、布條、開場白）和每個人「這週的新鮮事」（news）。

- 主題（THEMES）：換掉 SKILL.md 的 <the_party>、Sofia 的開場白、選單副標題、背景的布條
- 近況（NEWS）：每個人每週一件新的事。玩家問「How was your week? / What's new?」→ 他說這週的事
  - 存進玩家檔案 known 的類別是 news1 … news10（第幾週的近況），舊的近況不會被新的蓋掉
  - 約會也聊得到這週的近況，玩家提起以前的近況（關鍵字），他也會很感動
- 家鄉、主修、興趣、週末這 4 件事每週都一樣（約會的「記得的事」要靠它們）
"""
import re
from dataclasses import dataclass

from engine import calendar

NEWS_TOPIC = ("近況", r"\bhow('s| is| was| has)? (your|the) week\b|\bwhat'?s new\b|\bwhat is new\b|"
                      r"\bwhat (have|did) you (been )?(do|doing|up to)\b.*\b(week|lately|recently)\b|"
                      r"\bwhat have you been up to\b|\banything (new|interesting|fun)\b|\bhow have you been\b|"
                      r"\bwhat'?s up with you\b|\bwhat happened (this|last) week\b|\b(this|last) week\b.*\?")


@dataclass(frozen=True)
class Theme:
    week: int
    banner: str        # 背景布條（英文大寫）
    zh: str            # 選單副標題
    setting: str       # <the_party> 的內容
    greeting: str      # Sofia 的開場白


_JOIN = ("A new international student just joined the group. They are still learning English, so be friendly, "
         "patient and easy to understand.")

THEMES = {t.week: t for t in [
    Theme(1, "INTERNATIONAL MIXER", "國際學生交誼會",
          "It is Friday evening. There is an international student mixer in the dorm lounge, with snacks and music. "
          "You are one of three students chatting by the snack table.",
          "Hey, hi! Come join us! I'm Sofia. This is Kofi, and that's Hana. We were just talking about the snacks. "
          "Kofi made the rice!"),
    Theme(2, "MOVIE NIGHT", "電影之夜",
          "It is Friday evening. It is movie night in the dorm lounge. The movie has not started yet, and there is "
          "a big bowl of popcorn. You are one of three students sitting on the couch.",
          "Hey, hi! It's movie night! Come sit with us, we have popcorn. I'm Sofia, this is Kofi, and that's Hana."),
    Theme(3, "POTLUCK DINNER", "百樂餐（每個人帶一道菜）",
          "It is Friday evening. It is a potluck dinner in the dorm lounge: everyone brought one dish to share. "
          "You are one of three students standing by the long food table.",
          "Hi! Welcome to the potluck! Grab a plate. I'm Sofia, this is Kofi, and that's Hana. Everything smells "
          "so good tonight!"),
    Theme(4, "BOARD GAME NIGHT", "桌遊之夜",
          "It is Friday evening. It is board game night in the dorm lounge. You are one of three students at a table "
          "with cards and a half-finished game.",
          "Hey! Do you want to play with us? We need one more player. I'm Sofia, this is Kofi, and that's Hana."),
    Theme(5, "STUDY BREAK", "期中考前的讀書休息時間",
          "It is the evening before the midterm exam. The dorm has a study break in the lounge, with free pizza and "
          "hot tea. Everyone is a little tired and nervous. You are one of three students taking a break together.",
          "Hi! Taking a break too? Have some pizza, you deserve it. I'm Sofia, this is Kofi, and that's Hana."),
    Theme(6, "KARAOKE NIGHT", "卡拉 OK 之夜",
          "It is Friday evening. It is karaoke night in the dorm lounge, and people are taking turns singing. "
          "You are one of three students chatting near the back, waiting for your turn.",
          "Hey! Come here, we're waiting for our turn to sing. I'm Sofia, this is Kofi, and that's Hana. "
          "Are you going to sing too?"),
    Theme(7, "COSTUME PARTY", "變裝派對",
          "It is Friday evening. It is an autumn costume party in the dorm lounge, and many people are wearing "
          "funny costumes. You are one of three students chatting by the pumpkins.",
          "Hi! I love your look tonight! Come join us. I'm Sofia, this is Kofi, and that's Hana."),
    Theme(8, "DUMPLING NIGHT", "宿舍包餃子",
          "It is Friday evening. There is a dumpling-making night in the big dorm kitchen. You are one of three "
          "students folding dumplings at the same table. Nobody is very good at it yet.",
          "Hey! Come fold dumplings with us. Mine look terrible, haha. I'm Sofia, this is Kofi, and that's Hana."),
    Theme(9, "TALENT SHOW", "才藝表演",
          "It is Friday evening. It is the dorm talent show in the lounge. Between the acts, you are one of three "
          "students chatting in the audience.",
          "Hi! The next act starts in a few minutes. Come sit with us! I'm Sofia, this is Kofi, and that's Hana."),
    Theme(10, "SEE YOU AGAIN!", "期末告別派對",
          "It is Friday evening, the last week of the semester. It is the farewell party in the dorm lounge, with "
          "cake, music and a big photo wall. Everyone is happy but a little sad. You are one of three students "
          "chatting by the photo wall.",
          "Hi! I can't believe it's the last week! Come take a photo with us. I'm Sofia, this is Kofi, and that's Hana."),
]}

# 名字 → 第幾週 → (給那個角色看的事, 中文, 回答裡要出現的關鍵字)
NEWS = {
    "Sofia": {
        1: ("You joined the university photography club.", "加入攝影社", r"club"),
        2: ("You took the wrong bus and ended up at the airport.", "坐錯公車到了機場", r"bus|airport"),
        3: ("Your parents sent you a big box of Italian coffee.", "爸媽寄來一大箱義大利咖啡", r"coffee|box|parents"),
        4: ("Your model of a tiny house got the best grade in your design class.", "小房子模型拿到全班最高分",
            r"model|grade"),
        5: ("You studied in the library until midnight every day.", "每天在圖書館念到半夜", r"librar|midnight"),
        6: ("You took photos of the autumn leaves all over campus.", "拍了滿校園的秋天落葉", r"leaves|autumn"),
        7: ("You made your own costume: a paper castle you can wear.", "自己做了一套紙城堡裝", r"costume|castle"),
        8: ("You visited an old church downtown and drew its beautiful windows.", "去市中心的老教堂畫窗戶",
            r"church|window"),
        9: ("You are practicing a song for the talent show, and you are very nervous.", "在練才藝表演要唱的歌",
            r"song|sing"),
        10: ("You printed your favorite photos from the semester and made a small album.", "把這學期的照片做成相簿",
             r"album|print"),
    },
    "Kofi": {
        1: ("You found an African food store near campus.", "在學校附近找到非洲食材店", r"store|shop|market"),
        2: ("Your coding homework took ten hours because of one tiny bug.", "一個小 bug 讓作業寫了十小時",
            r"bug|ten hours|10 hours"),
        3: ("You tried a hamburger with peanut butter, and you liked it.", "吃了花生醬漢堡，還滿喜歡的",
            r"peanut|burger"),
        4: ("Your soccer team won its first game, three to one.", "足球隊贏了第一場（3 比 1）",
            r"\bwon\b|\bwin\b|three to one|3.1"),
        5: ("You made a small study app with practice questions for your friends.", "做了一個給朋友練習的讀書 app",
            r"\bapps?\b"),
        6: ("You bought your first winter jacket. It is very big.", "買了第一件冬天外套（超大件）", r"jacket|coat"),
        7: ("You got a part-time job helping students in the computer lab.", "在電腦教室找到打工", r"\blab\b|computer lab"),
        8: ("You called your little sister in Accra. She says she misses your cooking.", "打電話給妹妹，她想念他做的菜",
            r"sister"),
        9: ("You are practicing a comedy act for the talent show.", "在練才藝表演的喜劇", r"comed"),
        10: ("You booked a plane ticket to visit your family for the holidays.", "訂了放假回家的機票",
             r"ticket|plane|flight|fly"),
    },
    "Hana": {
        1: ("You bought a new sketchbook at the art store.", "在美術用品店買了新的素描本", r"new sketchbook|art store"),
        2: ("You saw a real seal at the harbor for the first time.", "第一次在港口看到海豹", r"seal|harbou?r"),
        3: ("You made onigiri, Japanese rice balls, for the first time here.", "第一次在這裡做飯糰",
            r"onigiri|rice balls?"),
        4: ("You joined a small study group, and now you talk a little more in class.", "加入讀書小組，上課比較敢說話",
            r"study group"),
        5: ("You were nervous about the midterm, so you drew comics to relax.", "期中考很緊張，畫漫畫放鬆",
            r"relax"),
        6: ("You looked at tiny sea animals with a microscope in the lab.", "在實驗室用顯微鏡看小小的海洋生物",
            r"microscope"),
        7: ("You got a handwritten letter from your grandmother in Osaka.", "收到奶奶從大阪寄來的手寫信",
            r"letter|grandm"),
        8: ("Your professor said your report about the ocean was very good.", "教授稱讚她的海洋報告",
            r"report|professor"),
        9: ("You finished a short comic about a sea turtle.", "畫完一篇海龜的短篇漫畫", r"turtle"),
        10: ("You decided to come back and study here again next year.", "決定明年還要回來念書",
             r"come back|next year"),
    },
}
NEWS_RE = {n: {w: re.compile(f[2], re.I) for w, f in weeks.items()} for n, weeks in NEWS.items()}


def clamp_week(week: int) -> int:
    return max(1, min(calendar.WEEKS, week))


def theme_for_week(week: int) -> Theme:
    return THEMES[clamp_week(week)]


def news_key(week: int) -> str:
    return f"news{clamp_week(week)}"


def news_week(cat: str) -> int | None:
    """「news3」→ 3；不是近況 → None。"""
    m = re.fullmatch(r"news(\d+)", cat)
    return int(m.group(1)) if m and int(m.group(1)) in THEMES else None


def news_fact(name: str, cat: str) -> tuple[str, str, str] | None:
    w = news_week(cat)
    return NEWS[name][w] if w else None


def news_re(name: str, cat: str):
    w = news_week(cat)
    return NEWS_RE[name][w] if w else None
