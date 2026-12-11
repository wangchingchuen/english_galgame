"""學生事務處：錢不夠用時，跟 Ms. Harper 申請緊急借款（最多 $60、不收利息、每週一還 $15）。

- 只在需要的時候出現在選單：錢少於 $40（快付不出生活費），或還有借款沒還完（卡片顯示還欠多少）
- 和手機、宿舍一樣沒有工具，程式從玩家的話判斷，借不借由程式決定：
  1. 說明來意（借錢）  2. 說明原因（生活費、餐費、帳單……）  3. 說要借多少（$10～$60，超過要重說）
  4. 說怎麼還（打工、薪水……）  → 程式用固定台詞說明還款方式，問玩家可不可以
  5. 玩家確認（yes / that works / I agree）→ 固定台詞核准，錢進帳；說不要可以改金額或離開
- 還款在 engine/events.py：每週一早上扣生活費之後還 $15（錢不夠就還得少一點）
- 結局的存款算「錢 − 還欠的」
"""
import re
from dataclasses import dataclass

from ai.npc import NpcReply
from engine.context import SceneContext
from engine.profile import english_delta
from scenes.base import SceneDef

MAX_LOAN = 60
MIN_LOAN = 10
REPAY = 15          # 每週一還多少（engine/events.py 用）
SHOW_BELOW = 40.0   # 錢少於這個數字，選單才出現學生事務處

ASK = re.compile(r"\b(borrow|loan|lend|need (some |a little )?(more )?money|financial (help|aid|support)|"
                 r"emergency (fund|money)|help with (my )?money)\b", re.I)
REASON = re.compile(r"\b(rent|food|groceries|meals?|bills?|living (cost|expense)s?|phone|ran out|run out|"
                    r"not enough money|no money|don'?t have (enough )?money|broke|can'?t (pay|afford)|cannot (pay|afford)|"
                    r"wallet|repairs?|doctor|medicine|tuition|books?|textbooks?)\b", re.I)
PLAN = re.compile(r"\b(pay (it |you |the money )?back|return (it|the money)|repay|paycheck|pay ?day|"
                  r"(my|a|part-time) job|work(ing)? (at|in|more|extra)|caf[eé]|shifts?|part-time|salary|wages?|"
                  r"scholarship|every (week|monday))\b", re.I)
YES = re.compile(r"^\W*(yes|yeah|yep|sure|ok(ay)?|of course|alright|all right)\b|\b(that works|sounds good|"
                 r"that'?s (fine|ok(ay)?|good|great|perfect)|i agree|i understand|no problem|deal)\b", re.I)
NO = re.compile(r"^\W*(no|nope|not really)\b|\b(too much|can'?t do that|that doesn'?t work)\b", re.I)
THANKS = re.compile(r"\b(thank(s| you)|appreciate|grateful)\b", re.I)
LEAVE = re.compile(r"\b(bye|goodbye|see you|have a (nice|good) (day|one)|i('ll| will) (go|leave)|never ?mind)\b", re.I)

WORDS = {"ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
         "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "a hundred": 100, "one hundred": 100}
ONES = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}


# 「$15 every Monday」「fifteen dollars a week」是在講還款，不是要借的金額
# （模擬玩家實測：確認時複述「$15 every Monday」，借款變成 $15）
REPAY_TALK = re.compile(r"(\$\s?\d+|\b\w+(-\w+)?)( dollars| bucks)?\s+(every|each|per|a|on) (week|monday)s?\b", re.I)


def amount(text: str) -> int | None:
    """玩家說的金額：「$40」「40 dollars」「forty-five」。沒說 → None。"""
    text = REPAY_TALK.sub(" ", text)
    m = re.search(r"\$\s?(\d{1,4})|\b(\d{1,4})\s?(dollars|bucks|usd)\b", text, re.I)
    if m:
        return int(m.group(1) or m.group(2))
    t = text.lower()
    m = re.search(r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[\s-](one|two|three|four|five|six|"
                  r"seven|eight|nine)\b", t)
    if m:
        return WORDS[m.group(1)] + ONES[m.group(2)]
    m = re.search(r"\b(a hundred|one hundred|hundred|ten|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
                  r"( dollars| bucks)?\b", t)
    if m and (m.group(2) or ASK.search(t) or re.search(r"\b(borrow|need|about|maybe|like)\b", t)):
        return WORDS[m.group(1)]
    m = re.search(r"\b(borrow|need|about|maybe)\b\D{0,12}\b(\d{2,4})\b", t)
    return int(m.group(2)) if m else None


# 已經說過金額之後，句子裡要有這些字才算「改金額」（模擬玩家實測：講還款計畫時說「two installments of
# twenty dollars」「$15 on the first Monday」，被當成新的借款金額）
CHANGE = re.compile(r"\b(borrow|lend|loan|need|instead|how about|make it|change|only)\b", re.I)


def new_amount(text: str, have: int) -> int | None:
    if not have:
        return amount(text)
    for s in re.split(r"(?<=[.?!])\s+", text):
        if CHANGE.search(s) and (n := amount(s)) is not None:
            return n
    return None


@dataclass
class LoanContext(SceneContext):
    money: float = 0.0
    owed: float = 0.0
    turns: int = 0
    asked: bool = False
    reason: str = ""
    amount: int = 0
    too_much: int = 0          # 剛剛說了超過上限的金額
    plan: str = ""
    terms_told: bool = False   # 程式說明了還款方式
    approved: bool = False
    declined: bool = False     # 玩家說還款方式不行
    thanked: bool = False
    left: bool = False
    script: str = ""           # terms / approve / bye

    @property
    def finished(self) -> bool:
        return self.approved or self.left

    @property
    def ready(self) -> bool:
        return self.asked and bool(self.reason) and bool(self.amount) and bool(self.plan)


class Loan(SceneDef):
    id = "loan"
    icon = "🏦"
    energy_cost = 10
    player_role = "the student"

    def tools(self):
        return []

    def logic(self):
        return {}

    # ---------- 選單 ----------
    def visible(self, profile) -> bool:
        if profile is None:
            return True
        d = profile.data
        return bool(d.get("loan")) or d["money"] < SHOW_BELOW

    def available(self, profile) -> tuple[bool, str]:
        if profile is not None and profile.data.get("loan"):
            owed = profile.data["loan"]["owed"]
            return False, f"還欠 ${owed:.0f}，每週一還 ${REPAY}；還清才能再借"
        if profile is not None and not self.visible(profile):
            return False, f"錢少於 ${SHOW_BELOW:.0f} 才能申請"
        return super().available(profile)

    def card(self, profile) -> dict:
        card = super().card(profile)
        if profile is not None and profile.data.get("loan"):
            card["subtitle"] = f"學生事務處 · 還欠 ${profile.data['loan']['owed']:.0f}"
        return card

    def new_context(self, profile=None) -> LoanContext:
        d = profile.data if profile is not None else {}
        return LoanContext(money=d.get("money", 0.0), owed=(d.get("loan") or {}).get("owed", 0.0))

    # ---------- 玩家的話 ----------
    def before_turn(self, ctx: LoanContext, text: str) -> None:
        ctx.turns += 1
        ctx.script, ctx.too_much = "", 0
        if THANKS.search(text):
            ctx.thanked = True
        if ASK.search(text):
            ctx.asked = True
        if (m := REASON.search(text)) and not ctx.reason:
            ctx.reason = m.group(0)
        n = new_amount(text, ctx.amount)
        if ctx.terms_told and not ctx.approved and YES.search(text) and not NO.search(text) and n in (None, ctx.amount):
            ctx.approved, ctx.script = True, "approve"
            return
        if n is not None and not ctx.approved:
            if n > MAX_LOAN:
                ctx.too_much = n
            elif n >= MIN_LOAN:
                if ctx.terms_told and n != ctx.amount:
                    ctx.terms_told = False      # 改了金額：重新說明
                ctx.amount = n
                ctx.asked = True                 # 說了要借多少，也算說明來意
        if (m := PLAN.search(text)) and not ctx.plan:
            ctx.plan = m.group(0)
        if ctx.terms_told and not ctx.approved and NO.search(text):
            ctx.declined = True
        if ctx.ready and not ctx.terms_told:
            ctx.terms_told, ctx.script = True, "terms"
            return
        if LEAVE.search(text) and ctx.turns > 1:
            ctx.left, ctx.script = True, "bye"

    def scripted_reply(self, ctx: LoanContext):
        if ctx.script == "terms":
            weeks = -(-ctx.amount // REPAY)
            return NpcReply(line=f"Okay. I can lend you ${ctx.amount}, with no interest. We'll take ${REPAY} from your "
                                 f"account every Monday, so it's paid back in about {weeks} week{'s' if weeks > 1 else ''}. "
                                 "Does that work for you?", emotion="happy")
        if ctx.script == "approve":
            return NpcReply(line=f"Great, it's approved. The ${ctx.amount} is in your account now. "
                                 "Take care of yourself, and come back if you need help.", emotion="happy")
        if ctx.script == "bye":
            return NpcReply(line="Okay. Take care, and come back anytime if you need help.", emotion="happy")
        return None

    def brief(self, ctx: LoanContext) -> str:
        lines = [f"The student has ${ctx.money:.2f}."]
        if ctx.too_much:
            lines.append(f"The student asked for ${ctx.too_much}, but the emergency loan is at most ${MAX_LOAN}. "
                         "Say so kindly and ask how much they need, up to that amount.")
        elif ctx.declined and ctx.terms_told:
            lines.append(f"The student is not sure about paying ${REPAY} every Monday. Say they can borrow a smaller "
                         "amount, or come back later. Ask what they want to do.")
        elif not ctx.asked:
            lines.append("Ask how you can help today.")
        elif not ctx.reason:
            lines.append("The student wants to borrow money. Ask kindly what the money is for (food? rent? a bill?).")
        elif not ctx.amount:
            lines.append(f"Ask how much they need. The emergency loan is ${MIN_LOAN} to ${MAX_LOAN}.")
        elif not ctx.plan:
            lines.append(f"They need ${ctx.amount}. Ask how they plan to pay it back (a job? their paycheck?).")
        else:
            lines.append("Answer the student's question briefly.")
        got = [f"reason: {ctx.reason}" if ctx.reason else "", f"amount: ${ctx.amount}" if ctx.amount else "",
               f"pay-back plan: {ctx.plan}" if ctx.plan else ""]
        if any(got):
            lines.append("What the student told you so far: " + "; ".join(g for g in got if g) + ".")
        lines.append("Do not say the loan is approved: the system does that.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def handout(self) -> dict:
        return {"title": "借款的句子 Asking for a loan", "button": "句子 Phrases", "icon": "💬", "sections": [
            {"heading": "說明來意和原因", "text": "I'd like to ask about an emergency loan. · I don't have enough money "
                                           "for food this week. · I have to pay my phone bill."},
            {"heading": "說金額", "text": f"Could I borrow forty dollars? · I need about $30. · (最多 ${MAX_LOAN})"},
            {"heading": "說怎麼還", "text": "I work at the café, so I can pay it back every week. · "
                                        "I get paid on Saturday."},
            {"heading": "確認、道謝", "text": "Yes, that works for me. · I understand. · Thank you so much for your help!"},
        ]}

    def _items(self, ctx: LoanContext) -> list[tuple[str, bool, str]]:
        return [("說明來意 Ask for a loan", ctx.asked, ""),
                ("說明原因 Explain why", bool(ctx.reason), ctx.reason),
                (f"說要借多少（${MIN_LOAN}～${MAX_LOAN}）", bool(ctx.amount),
                 f"${ctx.amount}" if ctx.amount else (f"${ctx.too_much} 太多了" if ctx.too_much else "")),
                ("說怎麼還 Pay-back plan", bool(ctx.plan), ctx.plan),
                ("確認還款方式 Agree to the terms", ctx.approved, f"每週一還 ${REPAY}" if ctx.terms_told else ""),
                ("有禮貌地道謝 Say thank you", ctx.thanked, "")]

    def snapshot(self, ctx: LoanContext) -> dict:
        items = [{"label": lab, "done": ok, "active": not ok, "note": note} for lab, ok, note in self._items(ctx)]
        rows = [{"label": "原因 Reason", "value": ctx.reason or "—"},
                {"label": "金額 Amount", "value": f"${ctx.amount}" if ctx.amount else "—"},
                {"label": "還款 Pay back", "value": f"${REPAY} / 每週一" if ctx.terms_told else "—"},
                {"label": "狀態 Status", "value": "✅ 核准 approved" if ctx.approved else "審核中"}]
        return {"objectives": {"title": "要做的事 To do", "items": items}, "wallet": None,
                "panel": {"title": "借款單 Loan form", "empty": "", "rows": rows,
                          "total": f"+${ctx.amount}" if ctx.approved else None},
                "handout": self.handout(), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: LoanContext) -> dict:
        items = [{"label": lab, "ok": ok, "note": note} for lab, ok, note in self._items(ctx)]
        notes = []
        if ctx.approved:
            notes.append(f"💵 借到 ${ctx.amount}，每週一早上自動還 ${REPAY}（不收利息）")
        else:
            missing = [lab for lab, ok, _ in self._items(ctx)[:4] if not ok]
            notes.append("沒有借到錢。" + (f"還缺：{'、'.join(missing)}" if missing else ""))
        if not ctx.thanked:
            notes.append("💡 離開前說「Thank you so much for your help!」")
        return {"items": items, "completed": sum(i["ok"] for i in items), "total_items": len(items),
                "summary_line": f"借到 ${ctx.amount}" if ctx.approved else "沒有借到錢", "notes": notes,
                "loan": ctx.amount if ctx.approved else 0}

    def profile_delta(self, ctx: LoanContext, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", [])}
        if ctx.approved:
            delta["money"] = ctx.amount
            delta["loan"] = {"owed": ctx.amount, "amount": ctx.amount}
        return delta


SCENE = Loan()
