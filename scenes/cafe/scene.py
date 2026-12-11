"""打工：Bean & Leaf Café 收銀（第一個能賺錢的場景）。玩家是收銀員，熟客 Jordan 來點一杯飲料。

- Jordan 的訂單（飲料、大小、牛奶、冷熱、加料、內用外帶）由程式隨機產生，只放在 Jordan 的 <current_state>
- 收銀機上的單子只根據「玩家講的話」：程式每句話解析一次（一句話裡同一欄出現兩個以上的選項 = 在問，不算寫入）
- 一句話講到三欄以上 = 複誦；程式比對訂單，告訴 Jordan 要說「對」還是要更正哪一項（50% 機率第一次複誦對之後改主意）
- 單子和訂單一樣、玩家說出正確總金額 → Jordan 用固定台詞付錢、給小費，場景結束
- 沒有工具：這個場景的狀態全部由程式從玩家的話判斷，NPC 只負責當客人
"""
import random
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from engine.context import SceneContext
from engine.profile import english_delta
from scenes.base import SceneDef

WAGE = 12.0           # 一班的薪水（點單完成）
WAGE_UNFINISHED = 6.0  # 沒做完：店長幫你收尾，只給一半
MAX_SHIFTS = 2           # 一天最多幾班：第二班是加班
EXTRA_SHIFT_BELOW = 50.0  # 錢少於這個數字才可以加班（錢不夠付生活費時多賺一點）

# 欄位 → (中文, 英文, 問這一欄的說法, {值: (英文, 中文, 句型)})
SLOTS = {
    "drink": ("飲料", "Drink", r"\bwhat (would|can|do|will|did)\b.*\b(like|get|have|want|order)\b|\border\b|"
              r"\bhelp you\b|\bwhat can i\b|\bwhich drink\b", {
        "latte": ("latte", "拿鐵", r"(?<!matcha )\blattes?\b"),
        "cappuccino": ("cappuccino", "卡布奇諾", r"\bcapp?uccinos?\b"),
        "americano": ("americano", "美式咖啡", r"\bamericanos?\b"),
        "mocha": ("mocha", "摩卡", r"\bmochas?\b"),
        "matcha": ("matcha latte", "抹茶拿鐵", r"\bmatcha\b"),
        "hot_chocolate": ("hot chocolate", "熱可可", r"\bhot (chocolate|cocoa)s?\b|\bcocoa\b"),
    }),
    "size": ("大小", "Size", r"\bsizes?\b|\bhow big\b", {
        "small": ("small", "小杯", r"\bsmall\b"),
        "medium": ("medium", "中杯", r"\bmedium\b"),
        "large": ("large", "大杯", r"\blarge\b|\bbig one\b"),
    }),
    "milk": ("牛奶", "Milk", r"\bmilk\b|\bdairy\b", {
        "whole": ("whole milk", "一般牛奶", r"\bwhole\b|\b(regular|normal) milk\b"),
        "oat": ("oat milk", "燕麥奶", r"\boats?\b"),
        "soy": ("soy milk", "豆漿", r"\bso(y|ya)\b"),
        "none": ("no milk", "不加奶", r"\bno milk\b|\bwithout milk\b|\bblack\b"),
    }),
    "temp": ("冷熱", "Hot / iced", r"\bhot or (iced|cold)\b|\b(iced|cold) or hot\b|\btemperature\b|\bwarm\b", {
        "hot": ("hot", "熱的", r"\bhot\b(?! (chocolate|cocoa))"),
        "iced": ("iced", "冰的", r"\biced?\b|\bcold\b"),
    }),
    "extra": ("加料", "Extras", r"\bextras?\b|\bsyrups?\b|\banything else\b|\badd anything\b|\banything to add\b", {
        "shot": ("extra shot", "多一份濃縮", r"\b(extra|double|another) (espresso )?shot\b|\bshot\b"),
        "vanilla": ("vanilla syrup", "香草糖漿", r"\bvanilla\b"),
        "none": ("no extras", "不加料", r"\bno extras?\b|\bnothing else\b|\bno (syrup|shot)s?\b|\bjust that\b"),
    }),
    "place": ("內用外帶", "For here / to go", r"\bhere or to go\b|\bto go or (for )?here\b|\beat (it )?here\b|"
              r"\btake it with you\b", {
        "here": ("for here", "內用", r"\bfor here\b|\beat in\b|\bdine in\b|\b(have|drink) it here\b"),
        "togo": ("to go", "外帶", r"\bto go\b|\btake ?away\b|\btake ?out\b"),
    }),
}
PRICES = {"latte": 400, "cappuccino": 400, "americano": 300, "mocha": 450, "matcha": 450, "hot_chocolate": 350}
ADD = {"size": {"medium": 50, "large": 100}, "milk": {"oat": 50, "soy": 50}, "extra": {"shot": 75, "vanilla": 50}}
POLITE = re.compile(r"\b(please|thanks?|thank you|have a (nice|good|great)|enjoy|sorry|excuse me|of course|"
                    r"no problem|you're welcome|good morning)\b", re.I)
CHANGE_SLOTS = ("size", "milk")
FIXED_ORDER = {"drink": "latte", "size": "medium", "milk": "oat", "temp": "iced", "extra": "none", "place": "togo"}


def g(p: str) -> re.Pattern:
    return re.compile(p, re.I)


VALUE_RE = {s: {v: g(spec[2]) for v, spec in vals.items()} for s, (_, _, _, vals) in SLOTS.items()}
ASK_RE = {s: g(ask) for s, (_, _, ask, _) in SLOTS.items()}


def en(slot: str, value: str | None) -> str:
    return SLOTS[slot][3][value][0] if value else "—"


def zh(slot: str, value: str | None) -> str:
    return SLOTS[slot][3][value][1] if value else "—"


def milk_choices(drink: str) -> list[str]:
    return ["none", "whole", "oat"] if drink == "americano" else ["whole", "oat", "soy"]


def random_order(rng: random.Random) -> dict:
    drink = rng.choice(list(PRICES))
    return {"drink": drink, "size": rng.choice(["small", "medium", "large"]),
            "milk": rng.choice(milk_choices(drink)),
            "temp": "hot" if drink == "hot_chocolate" else rng.choice(["hot", "iced"]),
            "extra": rng.choice(["none", "none", "shot", "vanilla"]) if drink != "hot_chocolate" else rng.choice(["none", "vanilla"]),
            "place": rng.choice(["here", "togo"])}


def price(order: dict) -> int:
    """訂單的價錢（分）。"""
    c = PRICES.get(order.get("drink"), 0)
    for slot, table in ADD.items():
        c += table.get(order.get(slot), 0)
    return c


def dollars(cents: int) -> str:
    return f"${cents / 100:.2f}"


def describe(order: dict) -> str:
    milk = "" if order["drink"] == "hot_chocolate" and order["milk"] == "whole" else f" with {en('milk', order['milk'])}"
    extra = "" if order["extra"] == "none" else f", {en('extra', order['extra'])}"
    temp = "" if order["drink"] == "hot_chocolate" else f"{order['temp']} "
    return f"a {order['size']} {temp}{en('drink', order['drink'])}{milk}{extra}, {en('place', order['place'])}"


# ---------- 解析玩家的話 ----------
def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.?!;])\s+|\n+", text.strip()) if s.strip()]


def read_sentence(s: str) -> tuple[dict, set]:
    """一句話 → (確定的欄位值, 問到的欄位)。同一欄講了兩個以上的值 = 在給選項，只算問到。"""
    found, asked = {}, set()
    for slot, vals in VALUE_RE.items():
        hits = [v for v, rx in vals.items() if rx.search(s)]
        if slot == "extra" and len(hits) > 1 and "none" in hits:  # "no syrup, just an extra shot"
            hits = [h for h in hits if h != "none"] if not re.search(r"\bor\b", s, re.I) else hits
        if len(hits) == 1:
            found[slot] = hits[0]
            asked.add(slot)
        elif hits:
            asked.add(slot)
        if ASK_RE[slot].search(s):
            asked.add(slot)
    return found, asked


def effective(ticket: dict, slot: str) -> str | None:
    """沒講的欄位，有預設的照預設：沒加料 = no extras；美式沒講牛奶 = 不加奶；熱可可一定是熱的。"""
    v = ticket.get(slot)
    if v:
        return v
    if slot == "extra" and ticket.get("drink"):
        return "none"
    if slot == "milk" and ticket.get("drink") == "americano":
        return "none"
    if slot == "temp" and ticket.get("drink") == "hot_chocolate":
        return "hot"
    if slot == "milk" and ticket.get("drink") == "hot_chocolate":
        return "whole"
    return None


UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def words_to_digits(text: str) -> str:
    toks = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", text.lower()).split()
    out, i = [], 0
    while i < len(toks):
        w = toks[i].strip(",.!?")
        tail = toks[i][len(toks[i].rstrip(",.!?")):]
        if w in TENS:
            n = TENS[w]
            nxt = toks[i + 1].strip(",.!?") if i + 1 < len(toks) else ""
            if nxt in UNITS[1:10]:
                n += UNITS.index(nxt)
                tail = toks[i + 1][len(toks[i + 1].rstrip(",.!?")):]
                i += 1
            out.append(f"{n}{tail}")
        elif w in UNITS:
            out.append(f"{UNITS.index(w)}{tail}")
        else:
            out.append(toks[i])
        i += 1
    return " ".join(out)


def amounts(text: str) -> list[int]:
    """玩家說的價錢（分）：$5.50、5.50、5 dollars 50、five fifty、five dollars and fifty cents。"""
    t = words_to_digits(text)
    found = []
    for m in re.finditer(r"\$?\s?(\d{1,3})\.(\d{1,2})\b", t):
        found.append(int(m.group(1)) * 100 + int(m.group(2).ljust(2, "0")))
    t2 = re.sub(r"\$?\s?\d{1,3}\.\d{1,2}\b", " ", t)
    for m in re.finditer(r"\$?\b(\d{1,3}) (dollars?|bucks?)(?:,? and)?(?: (\d{1,2})(?: cents?)?)?", t2):
        found.append(int(m.group(1)) * 100 + int(m.group(3) or 0))
    t3 = re.sub(r"\$?\b\d{1,3} (dollars?|bucks?)(?:,? and)?(?: \d{1,2}(?: cents?)?)?", " ", t2)
    for m in re.finditer(r"\$(\d{1,3})\b", t3):
        found.append(int(m.group(1)) * 100)
    t4 = re.sub(r"\$\d{1,3}\b", " ", t3)
    for m in re.finditer(r"\b(\d{1,2}) (\d{2})\b", t4):  # "five fifty" → 5 50
        found.append(int(m.group(1)) * 100 + int(m.group(2)))
    return found


# ---------- 狀態 ----------
@dataclass
class CafeContext(SceneContext):
    order: dict = field(default_factory=lambda: dict(FIXED_ORDER))
    original: dict = field(default_factory=dict)
    ticket: dict = field(default_factory=dict)    # 收銀機上的單子（只根據玩家的話）
    asked: set = field(default_factory=set)       # 玩家問過（或講過）的欄位
    new_asked: list = field(default_factory=list)  # 這一句問到的
    change: tuple | None = None                   # 改主意：(欄位, 新的值)；None = 不改
    changed: bool = False
    readback_ok: bool = False
    paid: bool = False
    just_paid: bool = False                       # 這一句付錢了（固定台詞）
    said_price: int | None = None
    price_ok: bool = False
    mistakes: int = 0
    polite_words: set = field(default_factory=set)  # 整場用過的禮貌說法（不同的才算）
    tip: float = 0.0
    event: str = ""                               # 這一句發生的事（給 brief）
    turns: int = 0

    @property
    def finished(self) -> bool:
        return self.paid


def ticket_matches(ctx: CafeContext) -> bool:
    return all(effective(ctx.ticket, s) == ctx.order[s] for s in SLOTS)


def wrong_slots(ctx: CafeContext) -> list[str]:
    return [s for s in SLOTS if effective(ctx.ticket, s) is not None and effective(ctx.ticket, s) != ctx.order[s]]


def missing_slots(ctx: CafeContext) -> list[str]:
    return [s for s in SLOTS if effective(ctx.ticket, s) is None]


def compute_tip(ctx: CafeContext) -> float:
    tip = 1.0
    if len(ctx.polite_words) >= 2:
        tip += 1
    if ctx.readback_ok and ctx.mistakes == 0:
        tip += 1
    return tip


def handle(ctx: CafeContext, text: str) -> None:
    """玩家的一句話：更新單子、判斷複誦和價錢，結果寫在 ctx.event 給 brief。"""
    ctx.turns += 1
    ctx.event = ""
    ctx.just_paid = False
    ctx.polite_words |= {m.group(0).lower() for m in POLITE.finditer(text)}
    said, asked = {}, set()
    for s in sentences(text):
        found, a = read_sentence(s)
        said.update(found)
        asked |= a
    if ctx.turns == 1:
        asked.add("drink")  # 第一句不管說什麼（打招呼），客人都會開始點
    ctx.new_asked = [s for s in SLOTS if s in asked and s not in ctx.asked]
    ctx.asked |= asked
    if said.get("drink") == "hot_chocolate":
        said.setdefault("temp", "hot")
    ctx.ticket.update(said)

    if ctx.paid:
        return
    if len(said) >= 3:  # 複誦
        wrong = wrong_slots(ctx)
        missing = missing_slots(ctx)
        if wrong:
            ctx.mistakes += 1
            s = wrong[0]
            ctx.event = (f"The cashier read your order back with a mistake: they said '{en(s, ctx.ticket.get(s))}', "
                         f"but you want '{en(s, ctx.order[s])}'. Correct them politely.")
        elif missing:
            ctx.event = (f"The cashier read your order back but did not say the {SLOTS[missing[0]][1].lower()}. "
                         f"Tell them: {en(missing[0], ctx.order[missing[0]])}.")
        else:
            ctx.readback_ok = True
            if ctx.change and not ctx.changed:
                s, new = ctx.change
                old = ctx.order[s]
                ctx.order[s] = new
                ctx.changed = True
                ctx.event = (f"The cashier read your order back correctly. Say yes, BUT then change your mind: "
                             f"ask for {en(s, new)} instead of {en(s, old)}. Say sorry for changing it.")
            else:
                ctx.event = "The cashier read your order back correctly. Say yes, that's right."

    cash = amounts(text)
    if cash:
        ctx.said_price = cash[-1]
        right = price(ctx.order)
        if not ticket_matches(ctx):
            problems = wrong_slots(ctx) or missing_slots(ctx)
            ctx.event = (f"The cashier told you a price, but your order is not right yet on the register "
                         f"({', '.join(SLOTS[p][1].lower() for p in problems)}). Tell them what you really want.")
        elif right in cash:
            ctx.price_ok = True
            ctx.paid = True
            ctx.just_paid = True
            ctx.tip = compute_tip(ctx)
        else:
            ctx.mistakes += 1
            ctx.event = (f"The cashier said the total is {dollars(cash[-1])}. That sounds wrong to you. "
                         "Ask them to check the menu prices again (do not say a number).")


class Cafe(SceneDef):
    id = "cafe"
    icon = "☕"
    energy_cost = 20
    player_role = "the cashier"

    def __init__(self):
        super().__init__()
        self.rng = random.Random()

    def tools(self):
        return []

    def logic(self):
        return {}

    def card(self, profile) -> dict:
        card = {**super().card(profile), "pay": f"+${WAGE:.0f}~{WAGE + 3:.0f}"}
        if self.shifts_today(profile) == 1 and card["available"]:
            card["subtitle"] += " · 加班（錢不多時可以多排一班）"
        return card

    def shifts_today(self, profile) -> int:
        if profile is None:
            return 0
        day = profile.data["day"]
        return sum(h.get("day") == day and h.get("scene") == self.id for h in profile.data.get("history", []))

    def worked_today(self, profile) -> bool:
        return self.shifts_today(profile) > 0

    def available(self, profile) -> tuple[bool, str]:
        n = self.shifts_today(profile)
        if n >= MAX_SHIFTS or (n and profile.data["money"] >= EXTRA_SHIFT_BELOW):
            why = "" if n >= MAX_SHIFTS else f"（錢少於 ${EXTRA_SHIFT_BELOW:.0f} 才能加班）"
            return False, f"今天已經上過班了{why}，明天再來"
        return super().available(profile)

    def new_context(self, profile=None) -> CafeContext:
        order = random_order(self.rng)
        change = None
        if self.rng.random() < 0.5:
            s = self.rng.choice([c for c in CHANGE_SLOTS if not (c == "milk" and order["drink"] == "hot_chocolate")])
            opts = (["small", "medium", "large"] if s == "size" else milk_choices(order["drink"]))
            change = (s, self.rng.choice([o for o in opts if o != order[s]]))
        return CafeContext(order=order, original=dict(order), change=change)

    def before_turn(self, ctx: CafeContext, text: str) -> None:
        handle(ctx, text)

    def scripted_reply(self, ctx: CafeContext):
        if not ctx.just_paid:
            return None
        tip = f" And I'll add a ${ctx.tip:.0f} tip." if ctx.tip else ""
        return NpcReply(line=f"{dollars(price(ctx.order))}, perfect. Here's my card.{tip} Thanks, have a good one!",
                        emotion="happy")

    def brief(self, ctx: CafeContext) -> str:
        o = ctx.order
        reveal = set(ctx.asked) | ({"temp"} if "drink" in ctx.asked else set())
        lines = [f"Your order (it is a secret list; say a detail only when the cashier asks): {describe(o)}.",
                 "Details the cashier has asked about so far: "
                 + (", ".join(f"{SLOTS[s][1].lower()} = {en(s, o[s])}" for s in SLOTS if s in reveal) or "nothing yet")]
        if ctx.paid:
            lines.append("You already paid. Say thanks and goodbye.")
        elif ctx.event:
            lines.append(f"What just happened: {ctx.event}")
        elif ctx.new_asked:
            lines.append("The cashier just asked about: " + ", ".join(
                f"{SLOTS[s][1].lower()} (answer: {en(s, o[s])})" for s in ctx.new_asked) + ". Answer that only.")
        else:
            lines.append("Answer the cashier briefly. Do not add new details they did not ask about.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def handout(self) -> dict:
        return {"title": "菜單和好用的句子 Menu", "button": "菜單 Menu", "icon": "📋", "sections": [
            {"heading": "飲料（小杯價）", "text": "latte $4.00 · cappuccino $4.00 · americano $3.00 · mocha $4.50 · "
                                            "matcha latte $4.50 · hot chocolate $3.50"},
            {"heading": "加價", "text": "medium +$0.50 · large +$1.00 · oat / soy milk +$0.50 · extra shot +$0.75 · "
                                      "vanilla syrup +$0.50 · whole milk、hot / iced、for here / to go 不加價"},
            {"heading": "要問的事", "text": "What can I get for you? · What size would you like: small, medium or large? · "
                                        "What kind of milk? · Hot or iced? · Anything else, like an extra shot or "
                                        "vanilla? · For here or to go?"},
            {"heading": "複誦和結帳", "text": "So that's a medium iced latte with oat milk, to go. Is that right? · "
                                         "That'll be $5.00, please. · Five dollars and fifty cents. / Five fifty."},
        ]}

    def snapshot(self, ctx: CafeContext) -> dict:
        items = []
        for s, (zhs, _, _, _) in SLOTS.items():
            v = ctx.ticket.get(s) or (effective(ctx.ticket, s) if s in ctx.asked else None)
            items.append({"label": f"{zhs} {SLOTS[s][1]}", "done": v is not None,
                          "active": s in ctx.asked and v is None,
                          "note": zh(s, v) if v else ("問過了，記下來" if s in ctx.asked else "")})
        items.append({"label": "複誦訂單 Read it back", "done": ctx.readback_ok, "active": not missing_slots(ctx),
                      "note": "✅" if ctx.readback_ok else ""})
        items.append({"label": "說出總金額 Tell the total", "done": ctx.price_ok,
                      "active": ctx.readback_ok and not ctx.price_ok,
                      "note": dollars(ctx.said_price) if ctx.said_price is not None else ""})
        rows = [{"label": f"{SLOTS[s][0]} {SLOTS[s][1]}", "value": en(s, effective(ctx.ticket, s))} for s in SLOTS]
        total = dollars(price({s: effective(ctx.ticket, s) for s in SLOTS})) if ctx.ticket.get("drink") else None
        return {"objectives": {"title": "點單 Take the order", "items": items}, "wallet": None,
                "panel": {"title": "收銀機 Register", "empty": "", "total": total, "rows": rows},
                "handout": self.handout(), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: CafeContext) -> dict:
        items = [{"label": f"{SLOTS[s][0]}：{zh(s, ctx.order[s])}", "ok": effective(ctx.ticket, s) == ctx.order[s],
                  "note": en(s, effective(ctx.ticket, s))} for s in SLOTS]
        items.append({"label": "複誦訂單", "ok": ctx.readback_ok, "note": ""})
        items.append({"label": f"總金額 {dollars(price(ctx.order))}", "ok": ctx.price_ok,
                      "note": dollars(ctx.said_price) if ctx.said_price is not None else "沒說 not said"})
        done = sum(i["ok"] for i in items)
        pay = WAGE + ctx.tip if ctx.paid else WAGE_UNFINISHED
        notes = []
        if ctx.changed:
            s = ctx.change[0]
            notes.append(f"🔁 Jordan 中途改了{SLOTS[s][0]}：{zh(s, ctx.original[s])} → {zh(s, ctx.order[s])}")
        if ctx.paid:
            why = []
            if len(ctx.polite_words) >= 2:
                why.append("有禮貌 +$1")
            if ctx.readback_ok and ctx.mistakes == 0:
                why.append("沒有出錯 +$1")
            notes.append(f"💵 薪水 ${WAGE:.0f} + 小費 ${ctx.tip:.0f}（基本 $1{'、' + '、'.join(why) if why else ''}）"
                         f" = ${pay:.0f}")
        else:
            notes.append(f"點單沒有完成，店長幫你收尾。今天只拿到一半的薪水 ${pay:.0f}。")
        return {"items": items, "completed": done, "total_items": len(items), "pay": pay, "tip": ctx.tip,
                "summary_line": f"點單 {'完成' if ctx.paid else '沒有完成'}，賺了 ${pay:.0f}", "notes": notes}

    def profile_delta(self, ctx: CafeContext, outcome, score) -> dict:
        delta = {"money": outcome["pay"], "energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", [])}
        if ctx.tip >= 2:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Cafe()
