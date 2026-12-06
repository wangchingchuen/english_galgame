"""手機壞了（突發事件）：FixIt 維修店的 Alex 檢查手機、報兩個方案，玩家要選對。

- 問題（螢幕裂、充不進電、泡水）和玩家的狀況（明天一定要用 / 錢不多）由 engine/events.py 隨機產生，存在情境卡
- 和打工、宿舍漏水一樣沒有工具：程式從玩家的話判斷
  1. 玩家講出手機怎麼了 → 技師檢查（brief 給技師真正的問題和兩個方案）
  2. 玩家講到照片／資料 → 記下要不要保留（說「已經備份了」「可以重置」= 不保留）
  3. 玩家選方案（express / today / fast vs. standard / cheap / two days）→ 資料還沒講就先請技師問；都有了就由程式說固定台詞送修
- 第一版用工具（check_phone / note_data / create_order），重播時 7B 模型嘴上說「快速維修已經開始」卻沒呼叫工具，
  結果變成沒有送修 → 改成程式判斷
"""
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from engine.context import SceneContext
from engine.events import PHONE_NEEDS, PHONE_PROBLEMS
from engine.profile import english_delta
from scenes.base import SceneDef

FIXED_CASE = {"problem": "screen", "need": "tomorrow", "model": "Pixel 7"}
SPEEDS = {"standard": ("一般維修", "ready in two days"), "express": ("快速維修", "ready today at 5 pm")}
FINDINGS = {
    "screen": "The screen glass is cracked and the touch layer is damaged. It needs a new screen.",
    "battery": "The battery is worn out and swollen a little. It needs a new battery.",
    "water": "There is water inside and some rust on the board. It needs a cleaning and a water damage repair.",
}
SYMPTOM = re.compile(r"\b(dropped|fell|won'?t (turn on|charge|work)|doesn'?t (turn on|charge|work)|"
                     r"can'?t (turn|charge)|not working|no work)\b", re.I)
DATA_TALK = re.compile(r"\b(photos?|pictures?|pics|data|backups?|backed|back(ed)? ?up|files?|contacts?|erase|"
                       r"delete|wipe|reset|memories|videos?|cloud|icloud)\b", re.I)
DATA_OK_TO_LOSE = re.compile(r"\b(already backed up|is backed up|are backed up|it'?s backed up|they'?re backed up|"
                             r"i have a backup|(it'?s|that'?s) (ok|okay|fine)( to)? (reset|erase|delete)|"
                             r"(you )?can (reset|erase|delete)|don'?t (need|care)|not important)\b", re.I)
EXPRESS = re.compile(r"\b(express|today|tonight|fast|faster|quick|quickly|5 ?pm|right away|asap|"
                     r"the (more )?expensive one|129|149|79)\b", re.I)
STANDARD = re.compile(r"\b(standard|normal|regular|cheap|cheaper|cheapest|two days|2 days|not in a hurry|"
                      r"no hurry|can wait|89|99|49)\b", re.I)


def problem_words(text: str, problem: str) -> bool:
    t = text.lower()
    return any(k in t for k in PHONE_PROBLEMS[problem][2])


def describes(text: str) -> bool:
    """這句話有沒有說出手機怎麼了（只說 broken 不算）。"""
    return any(problem_words(text, p) for p in PHONE_PROBLEMS) or bool(SYMPTOM.search(text))


def prices(problem: str) -> dict:
    _, _, _, std, exp = PHONE_PROBLEMS[problem]
    return {"standard": std, "express": exp}


def choice(text: str) -> str | None:
    e, s = bool(EXPRESS.search(text)), bool(STANDARD.search(text))
    if e == s:
        return None
    return "express" if e else "standard"


@dataclass
class PhoneContext(SceneContext):
    case: dict = field(default_factory=lambda: dict(FIXED_CASE))
    described: bool = False      # 玩家講出了真正的問題
    checked: bool = False        # 技師檢查過了（玩家講了問題之後）
    keep_data: bool | None = None
    wanted: str = ""             # 玩家選的方案（資料還沒講時先記著）
    speed: str = ""              # 送修的方案
    just_ordered: bool = False
    ask_data: bool = False       # 剛選了方案、資料還沒講：程式直接問
    money: float = 999.0
    event: str = ""

    @property
    def finished(self) -> bool:
        return bool(self.speed)


def handle(ctx: PhoneContext, text: str) -> None:
    ctx.event, ctx.just_ordered, ctx.ask_data = "", False, False
    if ctx.speed:
        return
    if problem_words(text, ctx.case["problem"]):
        ctx.described = True
    if not ctx.checked and describes(text):
        ctx.checked = True
        ctx.event = "checked"
    if DATA_TALK.search(text):
        ctx.keep_data = not DATA_OK_TO_LOSE.search(text)
    if ctx.checked and (c := choice(text)):
        if prices(ctx.case["problem"])[c] > ctx.money:
            ctx.event = f"cannot_afford:{c}"
        else:
            ctx.wanted = c
            ctx.ask_data = ctx.keep_data is None
    if ctx.wanted and ctx.keep_data is not None:
        ctx.speed, ctx.just_ordered = ctx.wanted, True


class Phone(SceneDef):
    id = "phone"
    icon = "📱"
    energy_cost = 10
    emergency = True
    player_role = "the customer"

    def tools(self):
        return []

    def logic(self):
        return {}

    def new_context(self, profile=None) -> PhoneContext:
        ev = profile.data.get("event") if profile is not None else None
        case = dict(ev["case"]) if ev and ev["kind"] == self.id else dict(FIXED_CASE)
        return PhoneContext(case=case, money=profile.data["money"] if profile is not None else 999.0)

    def before_turn(self, ctx: PhoneContext, text: str) -> None:
        handle(ctx, text)

    def scripted_reply(self, ctx: PhoneContext):
        if ctx.ask_data:  # 實測：交給模型問，它會改問「確定要一般維修嗎？」
            return NpcReply(line=f"Sure, the {ctx.wanted} repair. Before I start: are your photos and data backed up? "
                                 "The repair might reset the phone.", emotion="thinking")
        if not ctx.just_ordered:
            return None
        p = prices(ctx.case["problem"])[ctx.speed]
        data = ("I'll keep all your photos and data, don't worry." if ctx.keep_data else
                "Just so you know, we'll reset the phone, so the data on it will be erased.")
        return NpcReply(line=f"Okay, {ctx.speed} repair, ${p}, {SPEEDS[ctx.speed][1]}. {data} "
                             "We'll text you when it's ready!", emotion="happy")

    def brief(self, ctx: PhoneContext) -> str:
        lines = [f"The customer's phone: {ctx.case['model']}."]
        if not ctx.checked:
            lines.append("You have not checked the phone yet. Ask what happened to it (dropped? wet? battery?). "
                         "Do not guess what is wrong.")
            return "\n".join(lines)
        p = prices(ctx.case["problem"])
        lines.append(f"You checked the phone: {FINDINGS[ctx.case['problem']]}")
        lines.append(f"Options: standard ${p['standard']}, ready in two days; express ${p['express']}, ready today at 5 pm.")
        if ctx.event == "checked":
            lines.append("Tell the customer what you found and explain BOTH options. Ask which one they want.")
        elif ctx.event.startswith("cannot_afford"):
            c = ctx.event.split(":")[1]
            lines.append(f"The customer wants {c}, but they only have ${ctx.money:.0f}. Tell them it costs "
                         f"${p[c]} and suggest the other option.")
        elif ctx.wanted and ctx.keep_data is None:
            lines.append(f"The customer chose {ctx.wanted}. Before you place the order, ask: are your photos and data "
                         "backed up? (A repair may reset the phone.)")
        elif not ctx.wanted:
            lines.append("The customer has not chosen yet. Answer their question, then ask: standard or express?")
        if ctx.keep_data is not None and not ctx.wanted:
            lines.append(f"Data: {'keep everything' if ctx.keep_data else 'reset is OK'}.")
        lines.append("Do not say the order is placed: the system does that.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def case_card(self, case: dict) -> dict:
        name, story, _, _, _ = PHONE_PROBLEMS[case["problem"]]
        need, _ = PHONE_NEEDS[case["need"]]
        return {"title": "情境卡 · 手機壞了", "button": "情境卡 Case card", "icon": "🗂️", "sections": [
            {"heading": "發生了什麼", "text": f"你的 {case['model']} {name}：{story}。"},
            {"heading": "你的狀況", "text": need + "。"},
            {"heading": "很重要", "text": "手機裡有這學期的照片，還沒有備份，一定要保留。"},
            {"heading": "可能用到的字", "text": "cracked screen, the touch doesn't work, it won't charge, the battery "
                                          "dies fast, it fell in water, it won't turn on, back up, photos, "
                                          "how much, how long, express, standard"},
        ]}

    def right_speed(self, ctx: PhoneContext) -> str:
        return PHONE_NEEDS[ctx.case["need"]][1]

    def snapshot(self, ctx: PhoneContext) -> dict:
        right = self.right_speed(ctx)
        items = [
            {"label": f"說清楚問題：{PHONE_PROBLEMS[ctx.case['problem']][0]}", "done": ctx.described,
             "active": not ctx.described, "note": "✅" if ctx.described else ""},
            {"label": "照片一定要保留", "done": ctx.keep_data is True, "active": ctx.keep_data is False,
             "note": "✅" if ctx.keep_data else ("⚠️ 技師以為可以重置" if ctx.keep_data is False else "")},
            {"label": "選一個適合你的方案", "done": ctx.speed == right,
             "active": bool(ctx.wanted) and ctx.wanted != right,
             "note": SPEEDS[ctx.wanted][0] if ctx.wanted else ""},
        ]
        p = prices(ctx.case["problem"])
        rows = [{"label": "問題 Problem", "value": ctx.case["problem"] if ctx.checked else "—"}]
        if ctx.checked:
            rows += [{"label": "一般 Standard", "value": f"${p['standard']} · 2 days"},
                     {"label": "快速 Express", "value": f"${p['express']} · today"}]
        rows += [{"label": "資料 Data", "value": {None: "—", True: "keep", False: "reset OK"}[ctx.keep_data]},
                 {"label": "方案 Option", "value": ctx.wanted or "—"}]
        return {"objectives": {"title": "要做的事 To do", "items": items}, "wallet": None,
                "panel": {"title": "維修單 Repair ticket", "empty": "", "rows": rows,
                          "total": f"${p[ctx.speed]}" if ctx.speed else None},
                "handout": self.case_card(ctx.case), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: PhoneContext) -> dict:
        right = self.right_speed(ctx)
        p = prices(ctx.case["problem"])
        cost = p[ctx.speed] if ctx.speed else 0
        items = [
            {"label": f"說清楚問題：{PHONE_PROBLEMS[ctx.case['problem']][0]}", "ok": ctx.described, "note": ""},
            {"label": "照片保留", "ok": ctx.keep_data is True,
             "note": {None: "沒講 not said", True: "keep", False: "reset"}[ctx.keep_data]},
            {"label": f"方案：{SPEEDS[right][0]}", "ok": ctx.speed == right,
             "note": f"{SPEEDS[ctx.speed][0]} ${cost}" if ctx.speed else "沒有送修 no order"},
        ]
        done = sum(i["ok"] for i in items)
        notes = []
        if ctx.speed:
            notes.append(f"💳 維修費 ${cost}（{SPEEDS[ctx.speed][0]}）")
            if not ctx.keep_data:
                notes.append("📷 維修時手機被重置，這學期的照片都不見了……")
            if ctx.speed != right:
                notes.append("😣 明天收不到銀行驗證碼，要多跑一趟銀行（明天體力 -20）" if ctx.case["need"] == "tomorrow"
                             else f"💸 其實不急，選一般維修可以省 ${p['express'] - p['standard']}")
        else:
            notes.append("手機沒有送修，還是壞的（事件還在，可以再去一次）。")
        return {"items": items, "completed": done, "total_items": len(items), "cost": cost,
                "summary_line": f"送修 {SPEEDS[ctx.speed][0]} ${cost}" if ctx.speed else "沒有送修", "notes": notes}

    def profile_delta(self, ctx: PhoneContext, outcome, score) -> dict:
        delta = {"money": -outcome["cost"], "energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), "event_resolved": bool(ctx.speed)}
        if ctx.speed:
            tomorrow = {"note": "📱 手機修好了！" + ("照片都還在。" if ctx.keep_data else "可是照片都沒了……")}
            if ctx.speed != self.right_speed(ctx) and ctx.case["need"] == "tomorrow":
                tomorrow["energy_penalty"] = 20
            delta["tomorrow"] = [tomorrow]
        if outcome["completed"] == outcome["total_items"]:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Phone()
