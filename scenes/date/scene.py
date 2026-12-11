"""約會：週六下午和最熟的同學去 Silver Lake 湖邊散步、吃冰淇淋。戀愛線（約會、長期記憶、告白）。

- 對象由玩家檔案決定（for_profile）：已經在一起的人；不然是關係最好的同學（Sofia、Kofi、Hana，關係 ≥ 2）
- 長期記憶有兩個方向：
  - 玩家記得他：profile["known"]（派對、上次約會聊到的事）。玩家主動提起 → 他很感動
  - 他記得玩家：profile["memories"]（ai/memory.py 從玩家說過的話抽出、驗證過的事）。開頭他會主動問起
- 每個人除了派對的 4 件事，還有兩件只在約會時聊得到的事：夢想（dream）和心事（feelings）
- 每週不一樣（scenes/party/weeks.py）：他這週的近況（問 How was your week?）。
- 約會地點每週換（scenes/date/spots.py）：湖邊、農夫市集、美術館、水族館輪流，季節（天氣）照週數；花費看地點
  玩家提起以前聊過的近況（news1…news10），也算「記得的事」
- 程式從玩家的話判斷：提起記得的事、問問題、分享自己、回應或稱讚、約下次、道別、告白
- 告白由程式決定：好感（這次約會前的關係 + 這次約會加的分）≥ CONFESS_AT（20），而且之前約會過至少一次 → 成功；
  不然他溫柔地說「再多認識一下」。答覆都是固定台詞，不交給模型
- 沒有工具：NPC 只負責當約會對象
"""
import copy
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from ai.skills import SceneSkill
from engine import calendar
from engine.context import SceneContext
from engine.profile import english_delta
from scenes.base import SceneDef
from scenes.group import done_today, is_question
from scenes.party.scene import FACTS, LEAVE, TOPIC_RE, TOPICS, WARM, fact, fact_re, first_person, player_name, week_topics
from scenes.date.spots import bought, invite, setting, spot_for_week, strip_spot
from scenes.party.weeks import NEWS, clamp_week, news_week

MIN_REL = 2        # 關係到 2 才約得出來
CONFESS_AT = 20    # 告白成功需要的好感（和朋友門檻一樣；10 週的學期大約第 6 週才到。原本的 6 在學期模擬裡第 2 週就在一起了）
PRICE = 8.0        # 第 1 週（湖邊）的花費；每週的地點不一樣，花費見 spots.SPOTS

PARTNERS = {
    "Sofia": {
        "id": "sofia", "voice": "bf_isabella", "male": False,
        "persona": "You are Sofia, an exchange student. You are outgoing, warm and a bit dramatic in a cute way. "
                   "You love places, buildings and taking photos.",
        "greet": "Hi{name}! You came!",
        "couple": "Hi{name}! I missed you this week.",
        "plan": "a photo walk downtown together, with your old film camera",
        "yes": "Oh! Honestly? I was hoping you would say that. Yes. I like you too. A lot.",
        "no": "Oh... that's really sweet. I like spending time with you, but I want to know you a little better "
              "first. Can we keep hanging out like this?",
        "bye": "Bye{name}! Today was really nice. Text me when you get home, okay?",
        "bye_next": "Bye{name}! Don't forget our photo walk. I'll bring the camera!",
        "walk": "Come here, I'm taking a photo of us. Our first one!",
    },
    "Kofi": {
        "id": "kofi", "voice": "am_adam", "male": True,
        "persona": "You are Kofi, an international student. You are funny and relaxed, you love food, you make "
                   "small jokes, and you get a little nervous when things get serious.",
        "greet": "Hey{name}, you made it!",
        "couple": "Hey{name}! There you are. I missed you.",
        "plan": "come to watch your Saturday soccer game, or you cook jollof rice for them",
        "yes": "Wait, really? Haha, okay, my heart is beating like a drum right now. I like you too. A lot.",
        "no": "Oh, wow. Thank you for telling me. I really like hanging out with you, but let's get to know each "
              "other a bit more first, okay?",
        "bye": "See you{name}! This was fun. Next time, it's on you, haha.",
        "bye_next": "See you{name}! I'm already planning the menu for next time!",
        "walk": "Okay, okay. I'm smiling like an idiot, I know.",
    },
    "Hana": {
        "id": "hana", "voice": "af_nicole", "male": False,
        "persona": "You are Hana, an exchange student. You are kind and shy, but with this student you feel "
                   "comfortable, so you talk a little more than usual. You speak softly.",
        "greet": "Oh, hi{name}... I'm glad you came. Um...",
        "couple": "Hi{name}... I was looking forward to today all week.",
        "plan": "go to the aquarium downtown together and see the sea turtles",
        "yes": "I... I like you too. I was too shy to say it first. Thank you for saying it.",
        "no": "Oh... um. Thank you. I'm really happy, but I'm not ready yet. Can we be friends a little longer?",
        "bye": "Bye{name}... thank you for today. I had a really good time.",
        "bye_next": "Bye{name}... I'll look forward to it. Really.",
        "walk": "Can we... stay a little longer? I don't want today to end yet.",
    },
}

# 只在約會聊得到的事：名字 → 類別 → (事實, 中文, 他回答裡要有的關鍵字)
DEEP = {
    "Sofia": {"dream": ("Your dream is to design a big public library in Milan one day.", "想在米蘭蓋一座圖書館", r"librar"),
              "feelings": ("Sometimes you miss your grandmother and the big family lunch every Sunday.",
                           "想念奶奶和週日的家庭午餐", r"grandm|family|lunch|miss")},
    "Kofi": {"dream": ("Your dream is to open a small West African restaurant after you graduate.", "想開西非餐廳",
                       r"restaurant"),
             "feelings": ("You saw snow for the first time this year. It surprised you, and you still feel cold all the time.",
                          "第一次看到雪，一直覺得好冷", r"snow|cold")},
    "Hana": {"dream": ("Your dream is to work at a big aquarium and take care of sea turtles.", "想在水族館照顧海龜",
                       r"turtle|aquarium"),
             "feelings": ("You were scared to come abroad alone, and you still feel lonely sometimes.",
                          "一個人出國很害怕，有時候還是會寂寞", r"scared|lonely|alone|nervous")},
}
DEEP_TOPICS = {
    "dream": ("夢想", r"\bdreams?\b|\bfuture\b|\bafter (you )?graduat|\bwant to (be|do|become)\b|\bone day\b|"
                     r"\bgoals?\b|\bwhen you grow up\b|\bin ten years\b"),
    "feelings": ("心事", r"\bmiss\b|\bhomesick\b|\blonely\b|\bhard\b|\bdifficult\b|\bhow (do|are) you feel(ing)?\b|"
                         r"\bscared\b|\bworried\b|\bdo you like (it |living )?here\b|\blife here\b|\bhow is life\b|"
                         r"\bhow are you (really|doing)\b|\bdifferent from\b"),
}
DEEP_TOPIC_RE = {k: re.compile(p, re.I) for k, (_, p) in DEEP_TOPICS.items()}

DEEP_RE = {n: {c: re.compile(f[2], re.I) for c, f in cats.items()} for n, cats in DEEP.items()}
CAT_ZH = {**{k: v[0] for k, v in TOPICS.items()}, **{k: v[0] for k, v in DEEP_TOPICS.items()}}

# 玩家提起「記得的事」：比派對寬鬆的關鍵字會誤判（約會地點本身的字先拿掉，spots.strip_spot）
REMEMBER = {
    "Sofia": {"home": r"milan|ital", "major": r"architect", "hobby": r"photo|camera|film", "weekend": r"hik",
              "dream": r"librar", "feelings": r"grandm|sunday lunch"},
    "Kofi": {"home": r"accra|ghana", "major": r"computer|coding|programm", "hobby": r"cook|jollof",
             "weekend": r"soccer|football", "dream": r"restaurant", "feelings": r"snow"},
    "Hana": {"home": r"osaka|japan", "major": r"marine|biolog|ocean", "hobby": r"draw|comic|manga|sketch",
             "weekend": r"aquarium", "dream": r"turtle", "feelings": r"scared|lonely"},
}
REMEMBER_RE = {n: {c: re.compile(p, re.I) for c, p in cats.items()} for n, cats in REMEMBER.items()}


def remember_re(partner: str, cat: str):
    """玩家提起這件事的關鍵字；近況（news3）用那件事本身的關鍵字。"""
    return REMEMBER_RE[partner].get(cat) or fact_re(partner, cat)


def cat_zh(cat: str) -> str:
    w = news_week(cat)
    return f"第 {w} 週的近況" if w else CAT_ZH.get(cat, "")

GREET = re.compile(r"^\W*(hi|hello|hey|good (afternoon|morning|evening))\b|\bnice to see you\b", re.I)
REACT = re.compile(r"\bthat sounds\b|\bsounds (so |really )?(fun|great|nice|amazing|hard|cool|good|lovely|beautiful)\b|"
                   r"\bwow\b|\bthat'?s (so |really )?(cool|amazing|great|interesting|nice|sad|hard|awesome|beautiful|sweet)\b|"
                   r"\bi understand\b|\bi see\b|\bme too\b|\bi know (what you mean|how you feel)\b|\boh,? really\b|"
                   r"\bi'?m sorry to hear\b|\bthat must be\b", re.I)
COMPLIMENT = re.compile(r"\byou('re| are) (so |really |very )?(kind|funny|nice|sweet|smart|talented|cool|amazing|great|"
                        r"brave|cute|beautiful|interesting|fun)\b|\bi like (talking|spending time|being) with you\b|"
                        r"\byou look (nice|great|good|pretty|cute|beautiful)\b|\byour (photos?|drawings?|food|cooking|"
                        r"smile|camera|ideas?) (is|are|looks?) (so |really )?(great|amazing|beautiful|good|cool|nice)\b|"
                        r"\bi'?m (so |really )?(happy|glad) (to be here )?with you\b|\bi'?m (so |really )?(happy|glad) you\b", re.I)
NEXT = re.compile(r"\b(do you|would you|wanna|want to|can we|could we|shall we|let'?s)\b.*\b(again|next (time|week|weekend|"
                  r"saturday|sunday)|another time|together sometime|sometime)\b|\bnext time\b.*\b(we|together)\b|"
                  r"\bcan i (come|join|watch|see)\b", re.I)
CONFESS = re.compile(r"\bi (really |kind of |actually )?like you\b(?! (guys|all|too much to))|\bi('ve| have) (got )?feelings for you\b|"
                     r"\bi('m| am) in love with you\b|\bi love you\b|\bbe my (girlfriend|boyfriend|partner)\b|"
                     r"\bgo out with me\b|\bi have a crush on you\b|\bdate me\b", re.I)
SHARE = re.compile(r"^(i|i'm|i am|i've|my|me and)\b", re.I)


def choose_partner(data: dict) -> str | None:
    """已經在一起的人；不然關係最好的同學（同分：知道比較多他的事、再照名單順序）。"""
    rom = data.get("romance") or {}
    if rom.get("partner") in PARTNERS:
        return rom["partner"]
    rel, known = data.get("relationships", {}), data.get("known", {})
    ok = [n for n in PARTNERS if rel.get(n, 0) >= MIN_REL]
    if not ok:
        return None
    return max(ok, key=lambda n: (rel.get(n, 0), len(known.get(n, [])), -list(PARTNERS).index(n)))


def fact_of(partner: str, cat: str) -> tuple[str, str, str]:
    return DEEP[partner][cat] if cat in DEEP[partner] else fact(partner, cat)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.?!;])\s+|\n+", text.strip()) if s.strip()]


@dataclass
class DateContext(SceneContext):
    partner: str = "Sofia"
    day: int = 1
    week: int = 1
    rel_before: int = 0
    dates_before: int = 0
    dating: bool = False
    known: list = field(default_factory=list)      # 玩家原本就知道的事（類別）
    memories: list = field(default_factory=list)   # 他記得玩家的事
    name: str = ""
    turns: int = 0
    greeted: bool = False
    remembered: str = ""          # 玩家提起的、原本就知道的事（類別）
    questions: int = 0
    shared: int = 0
    share_note: str = ""
    topics: list = field(default_factory=list)     # 這一句問到的類別
    learned: list = field(default_factory=list)    # 這次約會新知道的事（他真的說了）
    deep_talk: list = field(default_factory=list)  # 這次約會他聊到的夢想、心事（之前知道的也算）
    reacted: bool = False
    complimented: bool = False
    next_date: bool = False
    mem_used: str = ""            # 他提起的、記得玩家的事
    left: bool = False
    polite_leave: bool = False
    confessed: str = ""           # "yes"、"no"、"again"（同一天又告白一次）、"love"（已經在一起）
    events: list = field(default_factory=list)     # 這一句發生的事（給 brief）
    script: str = ""              # 這一句用固定台詞：yes / no / again / love / bye

    @property
    def finished(self) -> bool:
        return self.left

    @property
    def deep(self) -> bool:
        return bool(self.deep_talk) or any(c in DEEP[self.partner] for c in self.learned)

    @property
    def points(self) -> int:
        remembered = bool(self.remembered) or (not self.known and bool(self.learned))
        return sum([remembered, self.questions >= 2, self.shared >= 1, self.deep,
                    self.reacted or self.complimented, self.next_date])

    @property
    def gain(self) -> int:
        return 2 if self.points >= 4 else 1 if self.points >= 2 else 0

    @property
    def affection(self) -> int:
        return self.rel_before + self.gain


class Date(SceneDef):
    id = "date"
    icon = "💕"
    energy_cost = 20
    player_role = "the student"
    partner = "Sofia"
    week = 1

    def tools(self):
        return []

    def logic(self):
        return {}

    # ---------- 依玩家檔案決定對象 ----------
    def for_profile(self, profile) -> "Date":
        data = profile.data if profile is not None else {}
        name = choose_partner(data) or self.partner
        p = PARTNERS[name]
        d = copy.copy(self)
        d.partner, d.npc, d.voice = name, name, p["voice"]
        week = calendar.week(data.get("day", 1))
        spot = spot_for_week(week)
        d.week, d.title = clamp_week(week), f"Saturday · {spot.name}"
        d.subtitle = f"約會 · 和 {name} {spot.zh}"
        body = re.sub(r"^It is a .*$", lambda _: setting(week), self.skill.body, count=1, flags=re.M)
        you = f", {data['player_name']}" if data.get("player_name") else ""
        dating = (data.get("romance") or {}).get("partner") == name
        greeting = f'{(p["couple"] if dating else p["greet"]).format(name=you)} {invite(week)}'
        d.skill = SceneSkill(self.skill.name, {**self.skill.meta, "npc": name, "voice": p["voice"], "greeting": greeting,
                                               "male": "true" if p["male"] else "false"}, body)
        return d

    def card(self, profile) -> dict:
        d = self.for_profile(profile)
        has = profile is not None and choose_partner(profile.data)
        return {**SceneDef.card(d, profile), "npc": d.partner if has else "？"}

    def available(self, profile) -> tuple[bool, str]:
        if profile is None:
            return True, ""
        if not choose_partner(profile.data):
            return False, f"先在派對或小組討論和同學變熟（關係 ≥ {MIN_REL}）"
        if done_today(profile, self.id):
            return False, "今天已經約會過了，下週末再約"
        week = calendar.week(profile.data["day"])
        price = spot_for_week(week).price
        if profile.data["money"] < price:
            return False, f"錢不夠（{spot_for_week(week).zh}要 ${price:.0f}：{bought(week)}）"
        return super().available(profile)

    def intro(self) -> dict:
        return {**super().intro(), "person": PARTNERS[self.partner]["id"], "spot": spot_for_week(self.week).id}

    def new_context(self, profile=None) -> DateContext:
        data = profile.data if profile is not None else {}
        n = self.partner
        return DateContext(partner=n, day=data.get("day", 1), week=clamp_week(calendar.week(data.get("day", 1))),
                           rel_before=data.get("relationships", {}).get(n, 0),
                           dates_before=data.get("dates", {}).get(n, 0),
                           dating=(data.get("romance") or {}).get("partner") == n,
                           known=list(data.get("known", {}).get(n, [])),
                           memories=list(data.get("memories", {}).get(n, [])), name=data.get("player_name", ""))

    # ---------- 玩家的話 ----------
    def before_turn(self, ctx: DateContext, text: str) -> None:
        ctx.turns += 1
        ctx.events, ctx.script = [], ""
        if ctx.turns <= 2 and GREET.search(text):
            ctx.greeted = True
        if (nm := player_name(text)) and nm not in PARTNERS:
            ctx.name = nm
        q = is_question(text)
        ctx.topics = [c for c, rx in {**TOPIC_RE, **DEEP_TOPIC_RE}.items() if rx.search(text)] if q else []
        ctx.topics = [c for c in week_topics(ctx.topics, ctx.week) if c not in ctx.learned][:2]
        if q:
            ctx.questions += 1
        for s in sentences(text):
            if SHARE.match(s) and not s.endswith("?") and len(s.split()) >= 4 and not CONFESS.search(s):
                ctx.shared += 1
                ctx.share_note = ctx.share_note or s[:40]
        said = strip_spot(text, spot_for_week(ctx.week))   # 在水族館說 aquarium 不算記得
        for c in ctx.known:
            if (rx := remember_re(ctx.partner, c)) and rx.search(said):
                if not ctx.remembered:
                    ctx.remembered = c
                    ctx.events.append(f"The student remembered something about you: \"{fact_of(ctx.partner, c)[0]}\" "
                                      "You are surprised and touched that they remembered. Say so warmly.")
                break
        if REACT.search(text):
            ctx.reacted = True
        if COMPLIMENT.search(text):
            ctx.complimented = True
            ctx.events.append("The student just said something nice about you. You are happy and a little shy. Thank them.")
        if NEXT.search(text) and not ctx.next_date:
            ctx.next_date = True
            ctx.events.append(f"The student wants to meet again. Say yes happily, and suggest: "
                              f"{PARTNERS[ctx.partner]['plan']}.")
        if CONFESS.search(text):
            if ctx.dating:
                ctx.script = "love"
            elif ctx.confessed in ("no", "again"):
                ctx.script = ctx.confessed = "again"
            elif ctx.dates_before >= 1 and ctx.affection >= CONFESS_AT:
                ctx.script = ctx.confessed = "yes"
                ctx.left = ctx.polite_leave = True
            else:
                ctx.script = ctx.confessed = "no"
            return
        if LEAVE.search(text) and ctx.turns > 1:
            ctx.left = True
            ctx.polite_leave = bool(WARM.search(text))
            ctx.script = "bye"

    def after_reply(self, ctx: DateContext, line: str) -> None:
        for c in ctx.topics:   # 學期模擬：夢想和心事都知道之後，「聊到夢想或心事」就永遠做不到了 → 聊到就算
            if c in DEEP[ctx.partner] and c not in ctx.deep_talk and DEEP_RE[ctx.partner][c].search(line):
                ctx.deep_talk.append(c)
        for c in ctx.topics:
            if c not in ctx.learned and c not in ctx.known:
                rx = DEEP_RE[ctx.partner].get(c) or fact_re(ctx.partner, c)
                if rx and rx.search(line):
                    ctx.learned.append(c)
        if not ctx.mem_used:
            for m in ctx.memories:
                words = [w for w in re.findall(r"[a-z]{4,}", m.lower()[len("the student"):])
                         if w not in {"from", "likes", "loves", "wants", "with", "really", "their", "studies"}]
                if words and any(w in line.lower() for w in words):
                    ctx.mem_used = m
                    break

    def scripted_reply(self, ctx: DateContext):
        p = PARTNERS[ctx.partner]
        you = f", {ctx.name}" if ctx.name else ""
        if ctx.script == "yes":
            return NpcReply(line=f"{p['yes']} {p['walk']}", emotion="happy")
        if ctx.script == "no":
            return NpcReply(line=p["no"], emotion="sorry")
        if ctx.script == "again":
            return NpcReply(line="Haha, you're sweet. Let's just enjoy today for now, okay?", emotion="happy")
        if ctx.script == "love":
            return NpcReply(line="I like you too. A lot. You know that, right?", emotion="happy")
        if ctx.script == "bye":
            return NpcReply(line=(p["bye_next"] if ctx.next_date else p["bye"]).format(name=you), emotion="happy")
        return None

    # ---------- 他看到的狀態 ----------
    def brief(self, ctx: DateContext) -> str:
        n = ctx.partner
        lines = [PARTNERS[n]["persona"], "", "About you (say these only when they fit; never invent other facts):"]
        lines += [f"- {c}: {f[0]}" for c, f in FACTS[n].items()]
        lines.append(f"- news (what happened to you this week): {NEWS[n][ctx.week][0]}")
        lines.append("Private things you only share if the student asks about your dreams or your feelings:")
        lines += [f"- {c}: {f[0]}" for c, f in DEEP[n].items()]
        knows = ctx.known + [c for c in ctx.learned if c not in ctx.known]
        def said(c):
            w = news_week(c)
            return f"(Earlier this semester) {fact_of(n, c)[0]}" if w and w != ctx.week else fact_of(n, c)[0]
        lines.append("What the student already knows about you: " + (" ".join(said(c) for c in knows) or "almost nothing yet"))
        lines.append(f"Today: {setting(ctx.week)}")
        lines.append(f"The student's name: {ctx.name or 'you do not know it'}.")
        if ctx.memories:
            lines.append("Things the student told you before (true; you remember them):")
            lines += [f"- {m}" for m in ctx.memories[-4:]]
            if ctx.turns <= 2 and not ctx.mem_used and not ctx.topics:
                lines.append("In this reply, also ask about ONE of these things in a short, natural way, "
                             "to show you remember.")
        if ctx.dating:
            lines.append("You and the student are a couple now. You can be a little affectionate, but keep it natural.")
        else:
            lines.append("You are not a couple. You like the student, but never confess your feelings yourself.")
        if ctx.confessed == "no":
            lines.append("Earlier the student said they like you, and you said you need more time. Be kind and normal.")
        if ctx.topics:
            say = " ".join(first_person(fact_of(n, c)[0]) for c in ctx.topics)
            asked = " and ".join("week" if c.startswith("news") else c for c in ctx.topics)
            lines.append(f"The student just asked about your {asked}. Answer in 1 or 2 short "
                         f"sentences, for example: \"{say}\"")
        lines += [f"Now: {e}" for e in ctx.events]
        if not ctx.topics and not ctx.events:
            lines.append("React to what the student just said, and keep the talk going.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def handout(self) -> dict:
        return {"title": "約會聊天的句子 Date talk", "button": "句子 Phrases", "icon": "💬", "sections": [
            {"heading": "提起記得的事", "text": "How was your hike last Sunday? · You said you love cooking, right? · "
                                           "Did you take any photos with your camera?"},
            {"heading": "問近況、夢想和心事", "text": "How was your week? · What's your dream for the future? · "
                                              "Do you miss home sometimes? · How do you feel about life here?"},
            {"heading": "回應、分享、稱讚", "text": "That sounds amazing! · I know how you feel. · Me too, I … · "
                                             "You're really kind. · I like spending time with you."},
            {"heading": f"在這裡可以聊 · {spot_for_week(self.week).name}", "text": spot_for_week(self.week).phrases},
            {"heading": "約下次、告白、道別", "text": "Would you like to do this again next weekend? · I really like you. · "
                                              "Thank you for today. I had a great time. See you!"},
        ]}

    def _known_text(self, ctx: DateContext) -> str:
        cats = ctx.known + [c for c in ctx.learned if c not in ctx.known]
        return "、".join(fact_of(ctx.partner, c)[1] for c in cats) or "—"

    def _items(self, ctx: DateContext) -> list[tuple[str, bool, str]]:
        n = ctx.partner
        remember = (("提起上次聊過的事", bool(ctx.remembered), cat_zh(ctx.remembered)) if ctx.known
                    else ("認識他的一件事", bool(ctx.learned), "、".join(cat_zh(c) for c in ctx.learned)))
        return [("打招呼 Say hi", ctx.greeted, ""),
                remember,
                (f"問 {n} 的事（2 個問題）", ctx.questions >= 2, f"{min(ctx.questions, 2)}/2"),
                ("分享你自己的事", ctx.shared >= 1, ctx.share_note),
                ("聊到夢想或心事", ctx.deep, "、".join(fact_of(n, c)[1] for c in ctx.deep_talk or
                                                  [c for c in ctx.learned if c in DEEP[n]])),
                ("回應或稱讚", ctx.reacted or ctx.complimented, "稱讚 ✨" if ctx.complimented else ""),
                ("約下次 Ask to meet again", ctx.next_date, ""),
                ("有禮貌地道別", ctx.polite_leave, "")]

    def snapshot(self, ctx: DateContext) -> dict:
        items = [{"label": lab, "done": ok, "active": not ok, "note": note} for lab, ok, note in self._items(ctx)]
        items[-1]["active"] = False
        hearts = "❤" * ctx.points + "♡" * (6 - ctx.points)
        status = {"yes": "💕 在一起了", "no": "還太早…", "again": "還太早…", "love": "💕"}.get(
            ctx.confessed or ("love" if ctx.dating else ""), "—")
        rows = [{"label": "好感 Affection", "value": f"{ctx.rel_before} → {ctx.affection}"},
                {"label": "今天的氣氛", "value": hearts},
                {"label": "約會", "value": f"第 {ctx.dates_before + 1} 次"},
                {"label": f"你知道 {ctx.partner}", "value": self._known_text(ctx)},
                {"label": f"{ctx.partner} 記得你", "value": "、".join(m[len("The student "):].rstrip(".")
                                                                    for m in ctx.memories[-3:]) or "—"},
                {"label": "關係", "value": status}]
        return {"objectives": {"title": f"約會 Date · {ctx.partner}", "items": items}, "wallet": None,
                "panel": {"title": f"❤ {ctx.partner}", "empty": "", "total": None, "rows": rows},
                "handout": self.handout(), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: DateContext) -> dict:
        items = [{"label": lab, "ok": ok, "note": note} for lab, ok, note in self._items(ctx)]
        n = ctx.partner
        notes = []
        if ctx.confessed == "yes":
            notes.append(f"💕 {n} 答應了！你們在一起了。")
        elif ctx.confessed in ("no", "again"):
            why = [] if ctx.dates_before >= 1 else ["先多約會一次"]
            if ctx.affection < CONFESS_AT:
                why.append(f"好感要到 {CONFESS_AT}（現在 {ctx.affection}）")
            notes.append(f"🌱 告白還太早：{'、'.join(why)}。")
        notes.append(f"💳 {spot_for_week(ctx.week).name}：{bought(ctx.week)} ${spot_for_week(ctx.week).price:.0f}")
        if ctx.mem_used:
            notes.append(f"🧠 {n} 記得你說過的事：{ctx.mem_used}")
        if ctx.known and not ctx.remembered:
            notes.append(f"💡 提起你知道的事（{self._known_text(ctx)}），{n} 會很開心")
        if not ctx.deep:
            notes.append("💡 試試問「What's your dream?」或「Do you miss home?」，可以聊得更深")
        line = f"和 {n} 的好感 {ctx.rel_before} → {ctx.affection}（今天 {ctx.points}/6 ❤）"
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(items),
                "summary_line": line, "notes": notes}

    def profile_delta(self, ctx: DateContext, outcome, score) -> dict:
        n = ctx.partner
        delta = {"energy": -self.energy_cost, "money": -spot_for_week(ctx.week).price, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), "relationships": {n: ctx.gain}, "dates": {n: 1},
                 "known": {n: list(ctx.learned)} if ctx.learned else {}}
        if ctx.confessed == "yes":
            delta["romance"] = {"partner": n, "day": ctx.day}
        if ctx.name:
            delta["player_name"] = ctx.name
        return delta

    def memory_targets(self, ctx: DateContext) -> list[str]:
        return [ctx.partner]



SCENE = Date()
