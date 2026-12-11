"""社交派對：宿舍交誼廳的國際學生聚會。Sofia、Kofi、Hana 三個人在聊天，玩家加入。

- 多人場景（scenes/group.py + ai/group.py）：每個人是一個 Agent，導演決定誰回話
- 每週主題不一樣（scenes/party/weeks.py）：電影之夜、百樂餐、卡拉 OK……換場地描述、開場白、布條
- 每個人有 4 件關於自己的事（家鄉、主修、興趣、週末計畫），加上每週一件新鮮事（近況，問 How was your week?）。玩家問到哪一類，程式在那個人的 <current_state>
  告訴他要回答什麼；他回答裡真的有那件事（關鍵字），才算玩家「知道了」
- Hana 很害羞：導演不會派她接沒叫她的話，玩家要叫她的名字、主動問她
- 追問：剛剛有人回答了自己的事，玩家接著問同一個人（why、what kind、really?、再問另一類）
- 玩家說要走了（bye、I have to go……）→ 每個人用固定台詞道別，場景結束
- 認識的事存進玩家檔案（known），之後的場景（戀愛）會用到
"""
import copy
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from ai.skills import SceneSkill
from engine import calendar
from engine.profile import english_delta
from scenes.group import GroupContext, GroupSceneDef, Member, done_today, is_question, named
from scenes.party.weeks import _JOIN, NEWS, NEWS_TOPIC, clamp_week, news_fact, news_key, news_re, theme_for_week

TOPICS = {  # 類別 → (中文, 問這一類的說法)
    "home": ("家鄉", r"\bwhere\b.*\b(from|grow up|grew up)\b|\bhome ?town\b|\b(which|what) (country|city)\b|"
                     r"\bfrom where\b|\bwhere is (your )?home\b"),
    "major": ("主修", r"\bmajors?\b|\bwhat\b.*\bstudy(ing)?\b|\bstudy\b.*\?|\bdepartment\b|\bsubject\b|"
                      r"\bwhat classes\b|\bwhat do you learn\b"),
    "hobby": ("興趣", r"\bhobb(y|ies)\b|\bfree time\b|\bfor fun\b|\blike to do\b|\binterest(s|ed)?\b|"
                      r"\bspare time\b|\bwhat do you (like|enjoy)\b|\bdo you like\b"),
    "weekend": ("週末", r"\bweekends?\b|\bsaturday\b|\bsunday\b|\bplans?\b|\bwhat are you doing\b"),
    "news": NEWS_TOPIC,   # 這週的近況：存成 news1 … news10（weeks.news_key）
}
TOPIC_RE = {k: re.compile(p, re.I) for k, (_, p) in TOPICS.items()}

# 名字 → 類別 → (給那個角色看的事實, 中文, 回答裡要出現的關鍵字)
FACTS = {
    "Sofia": {
        "home": ("You are from Milan, in the north of Italy.", "義大利米蘭", r"milan|ital"),
        "major": ("You study architecture. You are in your third year.", "建築", r"architect"),
        "hobby": ("You love film photography, and you always carry an old camera.", "底片攝影", r"photo|camera|film"),
        "weekend": ("On Sunday you are going hiking at Silver Lake.", "週日去 Silver Lake 健行", r"hik|lake"),
    },
    "Kofi": {
        "home": ("You are from Accra, the capital of Ghana.", "迦納阿克拉", r"accra|ghana"),
        "major": ("You study computer science.", "資訊工程", r"computer|coding|programm"),
        "hobby": ("You love cooking. Your jollof rice is famous in the dorm.", "做菜（jollof 飯）", r"cook|jollof|rice|food"),
        "weekend": ("On Saturday afternoon you play in a soccer game, and anyone can join.", "週六踢足球",
                    r"soccer|football|game|match"),
    },
    "Hana": {
        "home": ("You are from Osaka, Japan.", "日本大阪", r"osaka|japan"),
        "major": ("You study marine biology.", "海洋生物", r"biolog|marine|ocean|sea"),
        "hobby": ("You draw comics in your sketchbook.", "畫漫畫", r"draw|comic|manga|sketch"),
        "weekend": ("This weekend you are going to visit the aquarium downtown.", "去水族館", r"aquarium|fish"),
    },
}
FACT_RE = {n: {c: re.compile(f[2], re.I) for c, f in cats.items()} for n, cats in FACTS.items()}
BASE_FACTS = len(next(iter(FACTS.values())))  # 每個人固定的事（4 件）


def fact(name: str, cat: str) -> tuple[str, str, str]:
    """類別 → (事實, 中文, 關鍵字)。news3 這種是第 3 週的近況。"""
    return FACTS[name][cat] if cat in FACTS[name] else news_fact(name, cat)


def fact_re(name: str, cat: str):
    return FACT_RE[name][cat] if cat in FACT_RE[name] else news_re(name, cat)


def week_topics(topics: list[str], week: int) -> list[str]:
    """把問到的「news」換成這週的類別 news{week}。"""
    return [news_key(week) if c == "news" else c for c in topics]

CAST = [
    Member("sofia", "Sofia", "bf_isabella", False,
           "You are Sofia, an exchange student. You are outgoing, warm and talkative, and you like to make new "
           "people feel welcome."),
    Member("kofi", "Kofi", "am_adam", True,
           "You are Kofi, an international student. You are funny and relaxed, you love food and you make "
           "small jokes."),
    Member("hana", "Hana", "af_nicole", False,
           "You are Hana, an exchange student. You are kind but very shy. You speak quietly in short sentences, "
           "and you only talk when someone talks to you.", quiet=True),
]

INTRO = re.compile(r"\bmy name\b|\bcall me\b|\b(i'?m|i am) (from|an? (exchange|international|new|transfer) student)\b",
                   re.I)
NAME = re.compile(r"\b(?i:my name is|my name's|call me|i'?m|i am)\s+([A-Z][a-z]{1,14})\b")
NOT_NAMES = {"Sorry", "Fine", "Good", "Okay", "Ok", "Not", "So", "Just", "Very", "Really", "Happy", "Glad", "Here",
             "Also", "From", "Taiwanese", "Great", "New", "An", "A", "The", "In", "Going", "Still", "Sure", "Tired"}
FOLLOW = re.compile(r"\bwhy\b|\bhow (come|long|did|do|is|was|often)\b|\bwhat kind\b|\breally\b|\btell me more\b|"
                    r"\bwhat do you like about\b|\bis it\b|\bwhat's it like\b|\bwhat is it like\b|\bwhere is\b|"
                    r"\bwhat's your favou?rite\b|\bwhat is your favou?rite\b|\bcan i\b|\bwhen\b", re.I)
LEAVE = re.compile(r"\b(i (have|need|got) to go|i('ve| have)? got to go|i gotta go|i should (go|get going)|i'd better go|"
                   r"good ?night|good ?bye|bye|see you|i'?m (heading|going) (home|back|out))\b", re.I)
WARM = re.compile(r"\b(nice (to meet|meeting|talking|chatting)|it was (nice|great|fun)|thank(s| you)|had (fun|a great time)|"
                  r"see you)\b", re.I)


def first_person(fact: str) -> str:
    """「You study marine biology.」→「I study marine biology.」（實測：給 You 開頭的句子，Hana 照念「You study …」）"""
    s = re.sub(r"\bYou are\b", "I am", fact)
    s = re.sub(r"\byou are\b", "I am", s)
    s = re.sub(r"\b[Yy]ou\b", "I", s)
    return re.sub(r"\byour\b", "my", re.sub(r"\bYour\b", "My", s))


def asked_topics(text: str) -> list[str]:
    """這句話問了哪幾類（要是問句，或「tell me about」）。"""
    if not (is_question(text) or re.search(r"\btell me (about|more)\b", text, re.I)):
        return []
    return [c for c, rx in TOPIC_RE.items() if rx.search(text)]


def player_name(text: str) -> str | None:
    m = NAME.search(text)
    if m and m.group(1) not in NOT_NAMES and m.group(1) not in FACTS:
        return m.group(1)
    return None


@dataclass
class PartyContext(GroupContext):
    introduced: bool = False
    name: str = ""
    topics: list = field(default_factory=list)       # 這一句問到的類別
    learned: dict = field(default_factory=lambda: {n: [] for n in FACTS})  # 誰 → 玩家知道的類別（照順序）
    talked: dict = field(default_factory=lambda: {n: 0 for n in FACTS})    # 玩家叫名字或問了幾次
    answered: str = ""            # 上一句誰說了自己的事（追問用）
    answered_now: str = ""
    follow_up: bool = False
    follow_note: str = ""
    left: bool = False
    polite_leave: bool = False
    turns: int = 0
    week: int = 1

    @property
    def finished(self) -> bool:
        return self.left


class Party(GroupSceneDef):
    id = "party"
    icon = "🎉"
    energy_cost = 15
    player_role = "the new student"
    cast = CAST
    week = 1

    def for_profile(self, profile) -> "Party":
        """依週數換主題：場地描述（<the_party>）、開場白、選單副標題、布條。"""
        week = clamp_week(calendar.week(profile.data["day"])) if profile is not None else 1
        if week == self.week:
            return self
        t = theme_for_week(week)
        d = copy.copy(self)
        d.week = week
        d.subtitle = f"社交派對 · {t.zh}"
        body = re.sub(r"<the_party>.*?</the_party>", lambda _: f"<the_party>\n{t.setting}\n{_JOIN}\n</the_party>",
                      self.skill.body, flags=re.S)
        d.skill = SceneSkill(self.skill.name, {**self.skill.meta, "greeting": t.greeting, "subtitle": d.subtitle}, body)
        return d

    def card(self, profile) -> dict:
        return GroupSceneDef.card(self.for_profile(profile), profile)

    def intro(self) -> dict:
        return {**super().intro(), "banner": theme_for_week(self.week).banner}

    def new_context(self, profile=None) -> PartyContext:
        return PartyContext(week=self.week)

    def available(self, profile) -> tuple[bool, str]:
        if done_today(profile, self.id):
            return False, "今天已經去過派對了，明天再來"
        return super().available(profile)

    # ---------- 玩家的話 ----------
    def before_turn(self, ctx: PartyContext, text: str) -> None:
        ctx.turns += 1
        ctx.answered, ctx.answered_now = ctx.answered_now, ""
        if INTRO.search(text) or player_name(text):
            ctx.introduced = True
            ctx.name = player_name(text) or ctx.name
        ctx.topics = week_topics(asked_topics(text), ctx.week)
        targets = named(text, self.cast)
        for n in targets:
            ctx.talked[n] += 1
        # 追問：剛剛說了自己的事的人，玩家接著問他（叫名字或用 you）
        to_same = ctx.answered and (ctx.answered in targets or (not targets and re.search(r"\byou\b", text, re.I)))
        if to_same and is_question(text) and (FOLLOW.search(text) or
                                              any(c not in ctx.learned[ctx.answered] for c in ctx.topics)):
            if not ctx.follow_up:
                ctx.follow_note = f"追問 {ctx.answered}"
            ctx.follow_up = True
        if LEAVE.search(text) and ctx.turns > 1:
            ctx.left = True
            ctx.polite_leave = bool(WARM.search(text))

    def after_line(self, ctx: PartyContext, name: str, line: str) -> None:
        for c in ctx.topics:
            if c not in ctx.learned[name] and fact_re(name, c).search(line):
                ctx.learned[name].append(c)
                ctx.answered_now = name

    def scripted_lines(self, ctx: PartyContext):
        if not ctx.left:
            return None
        you = f", {ctx.name}" if ctx.name else ""
        lines = [("Sofia", NpcReply(line=f"Aw, okay! It was really nice to meet you{you}. See you around!", emotion="happy"))]
        if "weekend" in ctx.learned["Kofi"]:
            lines.append(("Kofi", NpcReply(line="Bye! Don't forget, soccer on Saturday. You're always welcome!",
                                           emotion="happy")))
        else:
            lines.append(("Kofi", NpcReply(line="See you! Take some food with you, there's a lot left!", emotion="happy")))
        if ctx.learned["Hana"]:
            lines.append(("Hana", NpcReply(line="Bye... thank you for talking with me. That was fun.", emotion="happy")))
        return lines

    # ---------- 每個人看到的狀態 ----------
    def brief_for(self, ctx: PartyContext, name: str) -> str:
        lines = ["About you (say these only when someone asks; never invent other facts):"]
        lines += [f"- {c}: {f[0]}" for c, f in FACTS[name].items()]
        lines.append(f"- news (what happened to you this week): {NEWS[name][ctx.week][0]}")
        lines.append(f"The new student's name: {ctx.name or 'you do not know it yet'}.")
        if ctx.topics:
            asked = ", ".join("your week" if c.startswith("news") else f"your {c}" for c in ctx.topics)
            say = " ".join(first_person(fact(name, c)[0]) for c in ctx.topics)
            lines.append(f"The new student just asked about {asked}. Answer about yourself in 1 or 2 short "
                         f"sentences, for example: \"{say}\"")
        else:
            lines.append("React to what the new student just said in 1 or 2 short sentences.")
        if ctx.second:
            lines.append("Someone already answered before you. Give only YOUR own short answer; do not repeat them.")
        if name == "Hana":
            if ctx.talked["Hana"] <= 1 and not ctx.learned["Hana"]:
                lines.append("You are nervous because the new student is talking to you. Answer in one short, quiet "
                             "sentence, and smile a little.")
            else:
                lines.append("You feel more comfortable with the new student now. You can ask them one question back.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def handout(self) -> dict:
        return {"title": "派對聊天的句子 Small talk", "button": "句子 Phrases", "icon": "💬", "sections": [
            {"heading": "加入、自我介紹", "text": "Hi, can I join you? · I'm Amy, I'm an exchange student from Taiwan. · "
                                           "Nice to meet you!"},
            {"heading": "問問題", "text": "Where are you from? · What's your major? · What do you do for fun? · "
                                       "Any plans for the weekend? · How was your week? · What about you, Hana?"},
            {"heading": "追問", "text": "Oh really? Why did you choose that? · What kind of …? · "
                                      "That sounds fun! How often do you …? · Tell me more!"},
            {"heading": "離開", "text": "It was really nice talking to you, but I have to go. See you! · "
                                      "Thanks, I had a great time. Good night!"},
        ]}

    def snapshot(self, ctx: PartyContext) -> dict:
        def known(n):
            return "、".join(fact(n, c)[1] for c in ctx.learned[n])
        items = [{"label": "自我介紹 Introduce yourself", "done": ctx.introduced, "active": not ctx.introduced,
                  "note": ctx.name}]
        for m in self.cast:
            hint = "（叫她的名字）" if m.quiet and not ctx.learned[m.name] else ""
            items.append({"label": f"認識 {m.name}{hint}", "done": bool(ctx.learned[m.name]),
                          "active": not ctx.learned[m.name], "note": f"{len(ctx.learned[m.name])}/{BASE_FACTS + 1}"})
        items.append({"label": "追問 Ask a follow-up", "done": ctx.follow_up, "active": not ctx.follow_up,
                      "note": ctx.follow_note})
        items.append({"label": "有禮貌地離開 Say goodbye", "done": ctx.polite_leave, "active": False, "note": ""})
        rows = [{"label": m.name, "value": known(m.name) or "—"} for m in self.cast]
        return {"objectives": {"title": f"派對 · {theme_for_week(ctx.week).zh}", "items": items}, "wallet": None,
                "panel": {"title": "你知道的事 What you learned", "empty": "", "total": None, "rows": rows},
                "handout": self.handout(), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: PartyContext) -> dict:
        items = [{"label": "自我介紹", "ok": ctx.introduced, "note": ctx.name}]
        for m in self.cast:
            items.append({"label": f"認識 {m.name}", "ok": bool(ctx.learned[m.name]),
                          "note": "、".join(fact(m.name, c)[1] for c in ctx.learned[m.name]) or "沒聊到"})
        items.append({"label": "追問", "ok": ctx.follow_up, "note": ctx.follow_note})
        items.append({"label": "有禮貌地離開", "ok": ctx.polite_leave,
                      "note": "" if ctx.polite_leave else ("只說了再見" if ctx.left else "沒有道別就走了")})
        friends = sum(bool(v) for v in ctx.learned.values())
        facts = sum(len(v) for v in ctx.learned.values())
        notes = []
        if not ctx.learned["Hana"]:
            notes.append("🤫 Hana 很害羞，沒被叫到名字就不會說話。下次試試「What about you, Hana?」")
        if ctx.learned["Hana"] and len(ctx.learned["Hana"]) >= 2:
            notes.append("😊 Hana 跟你聊開了")
        if not any(c.startswith("news") for v in ctx.learned.values() for c in v):
            notes.append("💡 每週大家都有新鮮事，試試問「How was your week?」")
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(items),
                "summary_line": f"認識了 {friends} 個朋友，知道 {facts} 件他們的事", "notes": notes}

    def profile_delta(self, ctx: PartyContext, outcome, score) -> dict:
        rel = {n: min(2, len(v)) for n, v in ctx.learned.items() if v}
        return {"energy": -self.energy_cost, "english": english_delta(score),
                "vocab_new": (score or {}).get("vocab", []), "relationships": rel,
                "known": {n: list(v) for n, v in ctx.learned.items() if v}, "player_name": ctx.name}

    def memory_targets(self, ctx: PartyContext) -> list[str]:
        """聊過天的人會記住玩家說的自己的事（下次約會會提起）。"""
        return [n for n in FACTS if ctx.learned[n] or ctx.talked[n]]


SCENE = Party()
