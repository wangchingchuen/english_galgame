"""學期結局：最後一天晚上，由程式從玩家檔案決定結局；最親近的角色寫一封告別信。

- 結局（compute）全部由程式判斷，用「配分」：五個面向（學業、英文、朋友、戀愛、存款）各自在自己的數字範圍裡
  換算成 0～100%（SCALES），再照權重（WEIGHTS）加成學期總分。結局看哪個面向最突出（比例最高）：
  - ENV 101 被當（F）→ 差一點就被當（有交往對象 → 湖邊的約定）；有交往對象而且總分 ≥ 75 → 完美的交換學期
  - 學業（成績和英文的平均，成績要 A 或 B）、朋友、存款、戀愛裡比例最高的那個 → 學霸、交到一群好朋友、精打細算、湖邊的約定
  - 最高的也不到 50% → 平凡但充實的學期
- 告別信（write_letter）交給 Claude Opus 5.5 扮演那個角色，用他記得玩家的事（profile["memories"]）寫。
  程式驗證：要是英文、長度合理、真的提到一件記得的事（或玩家的名字）；不合格或逾時就用固定的信
"""
import re

from engine import calendar

CLASSMATES = ("Sofia", "Kofi", "Hana")
# 10 週的門檻（兩週學期時是：朋友 3、英文 12 / 5、存款 100 / 50）。
# 一週大約有兩次派對、兩次小組討論，英文每場 -2～+2（每項最多 ±20），打工一週最多賺約 $90，
# 每週一扣生活費 $35（engine/events.py，第 2～10 週共 9 次）：天天打工、少花錢大概剩 $500，一週打工 3 次大概剩 $200
# 學期模擬（ai/semester.py，2026-12-11）之後再調：英文每項範圍 ±200、關係每人每週最多 +3。
# 中級玩家平均（上課、打工、派對、約會）一學期英文約 +620、和三個同學各約 +30；初學者同樣的玩法英文約 +130
FRIEND_AT = 20
FLUENT_AT, BETTER_AT = 450, 120
SAVER_AT, MONEY_GOOD = 300, 150

ENDINGS = {  # id → (圖示, 中文標題, 英文標題, 結語)
    "perfect": ("🌟", "完美的交換學期", "The Perfect Semester",
                "成績亮眼、英文進步、身邊還有一個重要的人。這學期會是你最常想起的回憶。"),
    "romance": ("💕", "湖邊的約定", "A Promise by the Lake",
                "成績不一定完美，但你在這裡遇見了一個人。下學期，你們約好還要一起去 Silver Lake。"),
    "scholar": ("🎓", "學霸交換生", "Top of the Class",
                "教授在你的成績單上寫了「Excellent work」。英文和專業都進步了，回國後大家都問你怎麼辦到的。"),
    "popular": ("🌍", "交到一群好朋友", "Friends Around the World",
                "Sofia、Kofi、Hana 都說暑假要來找你。你有了米蘭、阿克拉和大阪的沙發可以睡。"),
    "saver": ("💰", "精打細算的留學生", "The Smart Saver",
              "你把生活費管得很好，最後還剩下一筆錢，可以買機票去旅行。"),
    "struggle": ("📉", "差一點就被當", "A Close Call",
                 "ENV 101 沒有過。不過你撐完了一整個學期，下次會更好。"),
    "ordinary": ("🌱", "平凡但充實的學期", "A Quiet, Full Semester",
                 "沒有什麼大事，但每一天你都用英文過生活。這就是最大的進步。"),
}


def english_level(total: int) -> tuple[str, bool]:
    if total >= FLUENT_AT:
        return "流利 Fluent", True
    if total >= BETTER_AT:
        return "進步很多 Much better", True
    if total >= 0:
        return "還在努力 Getting there", False
    return "需要加油 Keep practicing", False


def closest(data: dict) -> str | None:
    """寫信的人：在一起的人；不然關係最好的同學（至少 1）。"""
    rom = (data.get("romance") or {}).get("partner")
    if rom:
        return rom
    rel = data.get("relationships", {})
    best = max(CLASSMATES, key=lambda n: (rel.get(n, 0), -CLASSMATES.index(n)))
    return best if rel.get(best, 0) >= 1 else None


# 每個面向的數字範圍：(最低, 最高)。超過最高算 100%，低於最低算 0%（學期模擬 ai/semester.py 的實測範圍）
SCALES = {
    "grade": (0, 100),      # ENV 101 總成績
    "english": (0, 600),    # 英文三項加總（每項 ±200；中級平均玩法約 +570、偷懶約 +300、初學者約 +130）
    "friends": (0, 30),     # 三個同學的平均關係（每人每週最多 +3 → 10 週最多 30）
    "money": (0, 600),      # 存款（錢 − 還欠的；天天打工約 $450）
}
WEIGHTS = {"grade": 30, "english": 25, "friends": 20, "romance": 10, "money": 15}   # 加起來 100
PERFECT_AT = 75     # 有交往對象、總分到這裡 → 完美的交換學期
STANDOUT_AT = 50    # 最突出的面向也不到這個比例 → 平凡但充實
ZH = {"grade": "學業", "english": "英文", "friends": "朋友", "romance": "戀愛", "money": "存款"}


def ratio(kind: str, value: float) -> float:
    lo, hi = SCALES[kind]
    return max(0.0, min(1.0, (value - lo) / (hi - lo)))


def scores(data: dict) -> dict:
    """五個面向各自的比例（0～1）和原始數字。"""
    rep = calendar.report(data).get(calendar.COURSE) or {}
    rel = data.get("relationships", {})
    owed = (data.get("loan") or {}).get("owed", 0)
    raw = {"grade": rep.get("total") or 0, "english": sum(data.get("english", {}).values()),
           "friends": sum(max(0, rel.get(n, 0)) for n in CLASSMATES) / len(CLASSMATES),
           "money": round(data.get("money", 0) - owed, 2)}
    out = {k: ratio(k, v) for k, v in raw.items()}
    out["romance"] = 1.0 if (data.get("romance") or {}).get("partner") else 0.0
    return {"ratio": out, "raw": raw, "letter": rep.get("letter") or "F", "owed": round(owed, 2)}


def compute(data: dict) -> dict:
    sc = scores(data)
    r, raw, grade = sc["ratio"], sc["raw"], sc["letter"]
    total = round(sum(WEIGHTS[k] * r[k] for k in WEIGHTS))
    eng = raw["english"]
    level, eng_ok = english_level(eng)
    rel = data.get("relationships", {})
    friends = [n for n in CLASSMATES if rel.get(n, 0) >= FRIEND_AT]
    partner = (data.get("romance") or {}).get("partner")
    money, owed = raw["money"], sc["owed"]

    # 結局看哪個面向最突出（學業 = 成績和英文的平均）
    standout = {"popular": r["friends"], "saver": r["money"]}
    if grade in ("A", "B"):   # 學霸要成績好（學期模擬：偷懶的人 D 也拿到學霸）
        standout["scholar"] = (r["grade"] + r["english"]) / 2
    if partner:
        standout["romance"] = r["romance"]
    if grade == "F":
        eid = "romance" if partner else "struggle"   # 被當了，但遇見了一個人
    elif partner and total >= PERFECT_AT:
        eid = "perfect"
    else:
        order = ["romance", "scholar", "popular", "saver"]   # 一樣高時照這個順序
        eid = max(standout, key=lambda k: (round(standout[k], 3), -order.index(k)))
        if standout[eid] * 100 < STANDOUT_AT:
            eid = "ordinary"
    icon, title, title_en, text = ENDINGS[eid]
    pct = {k: round(v * 100) for k, v in r.items()}
    dims = [
        {"key": "grade", "label": "🎓 ENV 101", "value": f"{grade}（{raw['grade']} 分）", "good": grade in ("A", "B")},
        {"key": "english", "label": "🗣️ 英文", "value": f"{level}（{eng:+d}）", "good": eng_ok},
        {"key": "friends", "label": "🤝 朋友", "value": "、".join(friends) or "還不熟", "good": bool(friends)},
        {"key": "romance", "label": "💕 戀愛", "value": partner or "—", "good": bool(partner)},
        {"key": "money", "label": "💵 存款", "value": f"${money:.2f}" + (f"（還欠 ${owed:.0f}）" if owed else ""),
         "good": money >= MONEY_GOOD},
    ]
    for d in dims:
        d["score"], d["weight"] = pct[d["key"]], WEIGHTS[d["key"]]
    top = max((k for k in WEIGHTS if k != "romance" or partner), key=lambda k: r[k])
    low = min((k for k in WEIGHTS if k != "romance"), key=lambda k: r[k])
    summary = (f"學期總分 {total} / 100。最突出的是{ZH[top]}（{pct[top]}%）"
               + (f"，{ZH[low]}還有進步的空間（{pct[low]}%）" if pct[low] < 60 and low != top else "") + "。")
    return {"id": eid, "icon": icon, "title": title, "title_en": title_en, "text": text, "dims": dims,
            "total": total, "summary": summary, "writer": closest(data), "letter": None, "day": data["day"]}


# ---------- 告別信 ----------
def to_you(memory: str) -> str:
    """「The student loves bubble tea.」→「you love bubble tea」"""
    m = re.match(r"(?i)the student('s)?\s+(\S+)(.*)", memory.strip().rstrip("."))
    if not m:
        return ""
    if m.group(1):
        return f"your {m.group(2)}{m.group(3)}"
    verb, rest = m.group(2), m.group(3)
    v = {"is": "are", "was": "were", "has": "have", "does": "do"}.get(verb.lower())
    if not v:
        if re.search(r"[^aeiou]ies$", verb):
            v = verb[:-3] + "y"
        elif re.search(r"(sh|ch|x|ss|o)es$", verb):
            v = verb[:-2]
        elif verb.endswith("s") and not verb.endswith("ss"):
            v = verb[:-1]
        else:
            v = verb
    rest = re.sub(r"\btheir\b", "your", re.sub(r"\bthey\b", "you", rest))
    return f"you {v}{rest}"


def fallback_letter(writer: str, name: str, memories: list[str], partner: bool) -> str:
    dear = name or "friend"
    lines = [f"Dear {dear},", "", "This semester went by so fast."]
    mem = [to_you(m) for m in memories[-2:] if to_you(m)]
    if mem:
        lines.append(f"I still remember that {mem[-1]}.")
    lines.append("Thank you for all the talks. Your English got so much better!" if not partner
                 else "Our walks by the lake are my favorite memory. I can't wait to see you again.")
    lines += ["", "Love," if partner else "Your friend,", writer]
    return "\n".join(lines)


LETTER_PROMPT = """{persona}
The exchange semester is over. Write a short, warm goodbye letter to the student{name_part}.
- Simple, friendly English, 3 to 5 sentences. Start with "Dear {dear},". End with your name, {writer}.
- {relation}
- The student TOLD you these things. You were not there, so never write "we" about them:
{memories}
  Mention one of them like this: "{example}"
- Never invent things you did together (trips, parties, study sessions, visits). Only talk about your
  feelings, the semester, and the future (for example: "I hope we can meet again").
- Write only the letter."""

SHARED = re.compile(r"\b(we|us|our|together)\b", re.I)
FUTURE_OR_FEELING = re.compile(r"\b(will|'ll|let'?s|hope|can'?t wait|someday|one day|next|miss|keep in touch|"
                               r"wish|want|would|should|could|glad|happy|grateful|thank)\b", re.I)
LAKE = re.compile(r"\b(lake|walks?|walked|ice cream)\b", re.I)
PAST_SHARED = re.compile(r"\b(those|the) times we\b|\bwe (were|went|had|did|visited|explored|tried|ate|studied|played|watched|spent|laughed|cried|"
                         r"danced|cooked|shared|stayed)\b|\bour (study|dorm|late|night|movie|road|weekend|trips?|"
                         r"adventures?|parties|party|sessions?|visits?|late-night|chats)\b", re.I)


def invented_together(text: str, hooks: set[str], couple: bool) -> str | None:
    """「我們一起去逛夜市」這種沒發生過的事：回傳那一句；沒有 → None。
    含 we/us/our 的句子只能講未來或心情；提到記得的事的句子不能有「我們」。交往對象的湖邊散步是真的（約會）。"""
    for sent in re.split(r"(?<=[.!?])\s+|\n+", text):
        if not SHARED.search(sent):
            continue
        low = sent.lower()
        if any(w in low for w in hooks):
            return sent
        if couple and LAKE.search(sent):
            continue
        if PAST_SHARED.search(sent) or not FUTURE_OR_FEELING.search(sent):
            return sent
    return None


def valid_letter(text: str, name: str, memories: list[str], couple: bool = False) -> bool:
    from ai.memory import content_words
    from ai.npc import is_not_english
    words = len(text.split())
    if is_not_english(text) or not 20 <= words <= 160 or re.search(r"[\[{<]", text):
        return False
    low = text.lower()
    hooks = {w for m in memories for w in content_words(m[len("the student"):])}
    if invented_together(text, hooks, couple):
        return False
    return bool(hooks and any(w in low for w in hooks)) or (not memories and bool(name) and name.lower() in low)


async def write_letter(data: dict, ending: dict, usage=None, preset: str | None = None) -> dict:
    """回傳 {"writer", "text", "by": "agent"|"fallback"}；沒有寫信的人回傳 None。"""
    writer = ending.get("writer")
    if not writer:
        return None
    from scenes.date.scene import PARTNERS
    name = data.get("player_name", "")
    memories = data.get("memories", {}).get(writer, [])
    partner = (data.get("romance") or {}).get("partner") == writer
    try:
        from ai import llm
        prompt = LETTER_PROMPT.format(
            persona=PARTNERS[writer]["persona"], name_part=f" named {name}" if name else "",
            dear=name or "friend", writer=writer,
            example=(f"I remember you told me that {to_you(memories[-1])}." if memories and to_you(memories[-1])
                     else "I hope we can meet again one day."),
            relation=("You two are a couple now; the letter can be sweet." if partner
                      else "You are good friends from class and the dorm party."),
            memories="\n".join(f"  - {m}" for m in memories[-4:]) or "  - (nothing special; talk about the semester)")
        msgs = [{"role": "user", "content": "Write the letter now. Reply with only the letter text."}]
        for _ in range(2):  # 不合格：告訴它哪一句有問題，重寫一次（接在同一段對話後面）
            resp = await llm.call("letter", system=prompt, messages=msgs, usage=usage, preset=preset)
            text = llm.text_of(resp).strip().strip('"')
            if valid_letter(text, name, memories, partner):
                return {"writer": writer, "text": text, "by": "agent"}
            bad = invented_together(text, set(), partner)
            msgs += [{"role": "assistant", "content": resp.content},
                     {"role": "user", "content": "Write the letter again. " + (
                         f'This sentence describes something you never did together: "{bad}". ' if bad else "")
                      + 'Use "I remember you told me that ...". Reply with only the letter text.'}]
    except Exception as e:  # 網路、API 錯誤：用固定的信
        print(f"[letter] {type(e).__name__}: {e}")
    return {"writer": writer, "text": fallback_letter(writer, name, memories, partner), "by": "fallback"}
