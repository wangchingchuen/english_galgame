"""錢包掉了去報案（突發事件）：Officer Reyes 填報案單，只知道玩家講出來的事。

- 錢包的樣子、掉的地點和時間、裡面有什麼、玩家的電話，由 engine/events.py 隨機產生，存在情境卡
- 警察每聽到一項就 fill_report；程式用關鍵字比對情境卡，畫面上即時顯示哪一欄寫對了，玩家可以更正
- 五欄都填了才能 submit_report。寫對幾欄 = 找回錢包的機率，結果在隔天早上揭曉
"""
import random
import re
from dataclasses import dataclass, field
from typing import Literal

from ai.npc import RunContextWrapper

from ai.npc import tool
from engine.context import SceneContext
from engine.events import COLORS, DIGIT_WORDS, FEATURES, LOCATIONS, NUMBER_WORDS, TIMES
from engine.profile import english_delta
from scenes.base import SceneDef, run_tool

FIELDS = {  # id → (中文, 英文)
    "description": ("錢包的樣子", "Description"),
    "location": ("在哪裡掉的", "Location"),
    "time": ("什麼時候", "Time"),
    "contents": ("裡面有什麼", "Contents"),
    "phone": ("你的電話", "Phone"),
}
Field_ = Literal["description", "location", "time", "contents", "phone"]
FIXED_CASE = {"location": 0, "time": 0, "color": 0, "feature": 0, "cash": 45, "phone": "555-0142"}


@dataclass
class PoliceContext(SceneContext):
    case: dict = field(default_factory=lambda: dict(FIXED_CASE))
    form: dict = field(default_factory=dict)     # 欄位 → 警察寫下的內容
    submitted: bool = False
    case_number: str = ""

    @property
    def finished(self) -> bool:
        return self.submitted


# ---------- 比對情境卡 ----------
def hit(text: str, kw: str) -> bool:
    """關鍵字要在字首：'9' 不會對到 '19'，'cat' 不會對到 'location'。"""
    return re.search(rf"(?<![a-z0-9]){re.escape(kw)}", text) is not None


def digits(text: str) -> str:
    t = text.lower()
    for w, d in DIGIT_WORDS.items():
        t = re.sub(rf"\b{w}\b", d, t)
    t = re.sub(r"\b(double|triple) (\d)", lambda m: m.group(2) * (2 if m.group(1) == "double" else 3), t)
    return re.sub(r"\D", "", t)


def truth(case: dict, field_id: str) -> str:
    """情境卡上的正確答案（中文，給玩家看）。"""
    if field_id == "description":
        return f"{COLORS[case['color']][0]}、{FEATURES[case['feature']][0]}"
    if field_id == "location":
        return LOCATIONS[case["location"]][0]
    if field_id == "time":
        return TIMES[case["time"]][0]
    if field_id == "contents":
        return f"現金 ${case['cash']}、學生證"
    return case["phone"]


def field_ok(case: dict, field_id: str, value: str) -> bool:
    v = value.lower()
    if field_id == "description":
        groups = [[COLORS[case["color"]][1]], FEATURES[case["feature"]][1]]
    elif field_id == "location":
        groups = [LOCATIONS[case["location"]][2]]
    elif field_id == "time":
        groups = TIMES[case["time"]][1]
    elif field_id == "contents":
        cash = case["cash"]
        groups = [[str(cash), NUMBER_WORDS.get(cash, str(cash)), NUMBER_WORDS.get(cash, "").replace("-", " ")],
                  ["id", "student card", "card"]]
    else:
        return digits(case["phone"]) in digits(value)
    return all(any(hit(v, k) for k in g if k) for g in groups)


def matched_fields(ctx: PoliceContext) -> list[str]:
    return [f for f in FIELDS if f in ctx.form and field_ok(ctx.case, f, ctx.form[f])]


def find_chance(ctx: PoliceContext) -> float:
    return len(matched_fields(ctx)) / len(FIELDS) if ctx.submitted else 0.0


# ---------- 純邏輯 ----------
def fill_report_logic(ctx: PoliceContext, field_id: str, value: str) -> str:
    if field_id not in FIELDS:
        return f"Rejected: field must be one of {', '.join(FIELDS)}."
    value = value.strip()
    if not value:
        return "Rejected: value is empty. Ask the student."
    again = field_id in ctx.form
    ctx.form[field_id] = value
    missing = [f for f in FIELDS if f not in ctx.form]
    nxt = f"Still empty: {', '.join(missing)}. Ask for the next one." if missing else \
        "All fields are filled. Read the report back briefly and call submit_report."
    return f"{'Corrected' if again else 'Written'}: {field_id} = {value}. {nxt}"


def submit_report_logic(ctx: PoliceContext) -> str:
    missing = [f for f in FIELDS if f not in ctx.form]
    if missing:
        return f"Rejected: the form is missing {', '.join(missing)}. Ask the student for them first."
    ctx.submitted = True
    ctx.case_number = f"LP-{2000 + int(digits(ctx.case['phone'])[-3:])}"
    return (f"Report filed. Case number {ctx.case_number}. Tell the student the case number, "
            "say you will call them if someone turns the wallet in, and say goodbye.")


LOGIC = {
    "fill_report": lambda ctx, a: fill_report_logic(ctx, str(a.get("field", "")).lower(), str(a.get("value", ""))),
    "submit_report": lambda ctx, a: submit_report_logic(ctx),
}


# ---------- Agent 工具 ----------
@tool
def fill_report(ctx: RunContextWrapper[PoliceContext], field: Field_, value: str) -> str:
    """Write one field of the lost-property report, using the student's words. Call again to correct a field.

    Args:
        field: description (color, material, special things), location, time, contents (what was inside), or phone.
        value: The detail in short English, e.g. "brown leather wallet" or "around 9 pm last night".
    """
    return run_tool(ctx.context, SCENE, "fill_report", {"field": field, "value": value})


@tool
def submit_report(ctx: RunContextWrapper[PoliceContext]) -> str:
    """File the report when every field is filled. Gives you a case number."""
    return run_tool(ctx.context, SCENE, "submit_report", {})


class Police(SceneDef):
    id = "police"
    icon = "🚓"
    energy_cost = 10
    emergency = True
    player_role = "the student"
    claims = {
        "fill_report": re.compile(r"\b(i'?ll (write|put|note) (that|it|this|them) down|let me (write|note|put) "
                                  r"(that|it|this|them) down|i'?ve (written|noted|put) (that|it|this|them|down)|"
                                  r"(i'?m )?writing (that|it|this) down)\b", re.I),
        "submit_report": re.compile(r"\b(report (is|has been) (filed|submitted)|i'?ve (filed|submitted)|"
                                    r"i'?ll (file|submit) (the|your|this) report|your case number|case number is)\b", re.I),
    }

    def __init__(self):
        super().__init__()
        self.rng = random.Random()  # 隔天找不找得到錢包（測試時可以換成固定種子）

    def tools(self):
        return [fill_report, submit_report]

    def logic(self):
        return LOGIC

    def new_context(self, profile=None) -> PoliceContext:
        ev = profile.data.get("event") if profile is not None else None
        case = dict(ev["case"]) if ev and ev["kind"] == self.id else dict(FIXED_CASE)
        return PoliceContext(case=case)

    def brief(self, ctx: PoliceContext) -> str:
        lines = ["Lost-property report form (only what the student told you):"]
        lines += [f"- {f}: {ctx.form.get(f, 'EMPTY')}" for f in FIELDS]
        missing = [f for f in FIELDS if f not in ctx.form]
        if ctx.submitted:
            lines.append(f"Report filed, case number {ctx.case_number}. Say goodbye kindly.")
        elif missing:
            lines.append(f"Still empty: {', '.join(missing)}. Ask about '{missing[0]}' next (one question).")
        else:
            lines.append("All fields filled: read the report back briefly, then call submit_report.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def case_card(self, case: dict) -> dict:
        return {"title": "情境卡 · 錢包不見了", "button": "情境卡 Case card", "icon": "🗂️", "sections": [
            {"heading": "發生了什麼", "text": f"早上要買早餐時發現錢包不見了。你最後一次用到錢包是{TIMES[case['time']][0]}，"
                                         f"在{LOCATIONS[case['location']][0]}。"},
            {"heading": "錢包長什麼樣子", "text": f"{truth(case, 'description')}。"},
            {"heading": "裡面有什麼", "text": f"現金 ${case['cash']}、學生證（student ID card）。"},
            {"heading": "你的電話", "text": case["phone"]},
            {"heading": "可能用到的字", "text": "lost, wallet, leather, canvas, zipper, keychain, library, cafeteria, "
                                          "around ... o'clock, cash, student ID card, phone number"},
        ]}

    def snapshot(self, ctx: PoliceContext) -> dict:
        ok = set(matched_fields(ctx))
        items = []
        for f, (zh, _) in FIELDS.items():
            written = f in ctx.form
            items.append({"label": f"{zh}：{truth(ctx.case, f)}", "done": f in ok, "active": written and f not in ok,
                          "note": "✅" if f in ok else ("⚠️ 警察寫的不一樣" if written else "")})
        items.append({"label": "送出報案單", "done": ctx.submitted, "active": len(ctx.form) == len(FIELDS) and not ctx.submitted,
                      "note": ctx.case_number})
        rows = [{"label": f"{zh} {en}", "value": ctx.form.get(f, "—")} for f, (zh, en) in FIELDS.items()]
        return {"objectives": {"title": "報案要說的事 Tell the officer", "items": items},
                "wallet": None,
                "panel": {"title": "報案單 Report form", "empty": "", "total": ctx.case_number or None, "rows": rows},
                "handout": self.case_card(ctx.case), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: PoliceContext) -> dict:
        ok = set(matched_fields(ctx))
        items = [{"label": f"{zh}：{truth(ctx.case, f)}", "ok": f in ok, "note": ctx.form.get(f, "沒寫 not written")}
                 for f, (zh, _) in FIELDS.items()]
        chance = round(find_chance(ctx) * 100)
        if ctx.submitted:
            notes = [f"📋 報案單寫對 {len(ok)}/{len(FIELDS)} 欄，找回錢包的機率 {chance}%。明天早上就會知道結果。"]
        else:
            notes = ["報案單沒有送出，錢包找不回來了。"]
        return {"items": items, "completed": len(ok), "total_items": len(FIELDS), "chance": chance,
                "summary_line": f"報案單寫對 {len(ok)}/{len(FIELDS)} 欄" + ("" if ctx.submitted else "（沒有送出）"),
                "notes": notes}

    def profile_delta(self, ctx: PoliceContext, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), "event_resolved": True}
        cash = ctx.case["cash"]
        if self.rng.random() < find_chance(ctx):
            delta["tomorrow"] = [{"money": cash, "note": f"🎉 有人把錢包送到 Campus Safety Office 了！退回 ${cash}"}]
        elif ctx.submitted:
            delta["tomorrow"] = [{"note": "😢 錢包還是沒有找到……"}]
        if outcome["completed"] == outcome["total_items"]:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Police()
