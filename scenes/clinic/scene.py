"""看醫生（突發事件）：Dr. Patel 只知道玩家講出來的事。

- 病情（哪個病、哪些症狀、什麼時候開始、對什麼過敏）由 engine/events.py 隨機產生，存在玩家檔案的情境卡
- 醫生把聽到的寫進病歷（record_symptom / record_history），程式用關鍵字比對情境卡，判斷玩家有沒有講清楚
- examine 給醫生「檢查結果」（真正的病），prescribe 由程式檢查：
  病歷寫了過敏還開會過敏的藥 → 直接拒絕；玩家沒講出過敏，醫生開了會過敏的藥 → 結果變成「藥物過敏」
- 流程不強制，但開藥前一定要先問過敏、先檢查（程式擋）
"""
import re
from dataclasses import dataclass, field
from typing import Literal

from ai.npc import RunContextWrapper

from ai.npc import tool
from engine import events
from engine.context import SceneContext
from engine.events import ALLERGY_ZH, ILLNESSES, ONSETS, SYMPTOMS
from engine.profile import english_delta
from scenes.base import SceneDef, run_tool

FEE = 15
MIN_SYMPTOMS = 2  # 至少知道兩個症狀才能檢查

Medicine = Literal["ibuprofen", "acetaminophen", "amoxicillin", "azithromycin", "oral rehydration salts"]
MEDS = {
    "ibuprofen": {"for": "flu", "conflict": "ibuprofen",
                  "how": "Take 1 tablet every 6 to 8 hours with food, no more than 3 a day, for 3 days."},
    "acetaminophen": {"for": "flu", "conflict": None,
                      "how": "Take 2 tablets every 6 hours when you need them, no more than 8 a day."},
    "amoxicillin": {"for": "strep", "conflict": "penicillin",
                    "how": "Take 1 capsule 3 times a day for 10 days. Finish all of it, even if you feel better."},
    "azithromycin": {"for": "strep", "conflict": None, "how": "Take 1 tablet once a day for 5 days."},
    "oral rehydration salts": {"for": "food", "conflict": None,
                               "how": "Mix 1 packet with 1 cup of clean water. Drink it in small sips, "
                                      "one cup after each time you go to the bathroom."},
}
GUIDE = ("Clinic guide (choose by the exam result and the recorded allergy):\n"
         "- Flu: ibuprofen for fever and pain. If allergic to ibuprofen: acetaminophen.\n"
         "- Strep throat: amoxicillin (a penicillin antibiotic). If allergic to penicillin: azithromycin.\n"
         "- Food poisoning: oral rehydration salts.")
SYMPTOM_EN = {"fever": "fever", "headache": "headache", "sore_throat": "sore throat", "cough": "cough",
              "body_aches": "body aches", "swollen_neck": "swollen (neck)", "stomachache": "stomachache",
              "diarrhea": "diarrhea", "vomiting": "throw up / vomit"}
OUTCOME_ZH = {"treated": "拿到對的藥", "reaction": "開到會過敏的藥", "wrong": "藥不太對症", None: "沒有拿到藥"}

FIXED_CASE = {"illness": "flu", "symptoms": ["fever", "headache", "cough"], "onset": 0, "allergy": "ibuprofen"}


@dataclass
class ClinicContext(SceneContext):
    case: dict = field(default_factory=lambda: dict(FIXED_CASE))
    chart: list = field(default_factory=list)          # 醫生寫下的症狀原文
    matched: list = field(default_factory=list)        # 對上情境卡的症狀 id
    started: str = ""
    started_ok: bool = False
    allergy: str = ""                                  # 醫生記下的過敏（原文）
    allergy_ok: bool = False
    examined: bool = False
    medicine: str = ""
    outcome: str | None = None                         # treated / reaction / wrong
    fee: float = FEE

    @property
    def finished(self) -> bool:
        return bool(self.medicine)


# ---------- 純邏輯 ----------
def symptom_ids(text: str) -> list[str]:
    t = text.lower()
    return [sid for sid, (_, kws) in SYMPTOMS.items() if any(k in t for k in kws)]


ALLERGY_TALK = re.compile(r"allerg|penicillin|ibuprofen|\b(no|none|nope|not|nothing|don'?t)\b", re.I)
TIME_TALK = re.compile(r"\b(ago|yesterday|last|since|today|tonight|morning|afternoon|evening|night|noon|hours?|"
                       r"days?|weeks?|started|began|o'?clock|am|pm|monday|tuesday|wednesday|thursday|friday|"
                       r"saturday|sunday)\b|\d", re.I)


def canonical_allergy(value: str) -> str:
    v = value.lower()
    if re.search(r"penicillin|amoxicillin|antibiotic", v):
        return "penicillin"
    if re.search(r"ibuprofen|advil|motrin|nsaid", v):
        return "ibuprofen"
    if re.search(r"\b(no|none|not|nothing|don'?t)\b", v):
        return "none"
    return "other"


def record_symptom_logic(ctx: ClinicContext, symptom: str) -> str:
    symptom = symptom.strip()
    if not symptom:
        return "Rejected: symptom is empty."
    if symptom.lower() in (s.lower() for s in ctx.chart):
        return f"'{symptom}' is already on the chart."
    ctx.chart.append(symptom)
    for sid in symptom_ids(symptom):
        if sid in ctx.case["symptoms"] and sid not in ctx.matched:
            ctx.matched.append(sid)
    n = len(ctx.chart)
    nxt = "Ask about other symptoms." if n < MIN_SYMPTOMS else "Ask what else you need (when it started, allergies), or examine."
    return f"Written on the chart: {symptom}. ({n} symptom{'s' if n > 1 else ''} so far.) {nxt}"


def record_history_logic(ctx: ClinicContext, item: str, value: str) -> str:
    value = value.strip()
    if item == "started":
        if not TIME_TALK.search(ctx.player_text):   # 實測：病人只說「我也咳嗽」，醫生就自己寫了 last night
            return ("Rejected: the patient did not say when it started in their last message. "
                    "Do not guess. Ask: \"When did it start?\"")
        ctx.started = value
        ctx.started_ok = any(k in value.lower() for k in ONSETS[ctx.case["onset"]][2])
        return f"Written on the chart: started {value}."
    if item == "allergy":
        # 實測：病人還沒提過敏，醫生就自己寫了 none。過敏一定要是病人這一句講的
        if not ALLERGY_TALK.search(ctx.player_text):
            return ("Rejected: the patient did not talk about allergies in their last message. "
                    "Do not guess. Ask: \"Do you have any allergies to medicine?\"")
        ctx.allergy = value or "none"
        ctx.allergy_ok = canonical_allergy(ctx.allergy) == ctx.case["allergy"]
        return f"Written on the chart: allergy = {ctx.allergy}."
    return "Rejected: item must be started or allergy."


def examine_logic(ctx: ClinicContext) -> str:
    if len(ctx.chart) < MIN_SYMPTOMS:
        return (f"Rejected: you only know {len(ctx.chart)} symptom(s). Ask the patient how they feel and "
                "record at least two symptoms first.")
    ctx.examined = True
    return f"Exam findings: {ILLNESSES[ctx.case['illness']]['exam']} Tell the patient in simple words."


def prescribe_logic(ctx: ClinicContext, medicine: str) -> str:
    med = MEDS.get(medicine.lower().strip())
    if med is None:
        return f"Rejected: unknown medicine. Choose one of: {', '.join(MEDS)}."
    if not ctx.allergy:
        return "Rejected: ask the patient about allergies to medicine first, and record it with record_history."
    if not ctx.examined:
        return "Rejected: examine the patient first."
    recorded = canonical_allergy(ctx.allergy)
    if med["conflict"] and med["conflict"] == recorded:
        return f"Rejected: the chart says the patient is allergic to {recorded}. Choose another medicine."
    ctx.medicine = medicine.lower().strip()
    if med["conflict"] and med["conflict"] == ctx.case["allergy"]:
        ctx.outcome = "reaction"   # 玩家沒講清楚過敏：醫生不知道，程式知道
    elif med["for"] != ctx.case["illness"]:
        ctx.outcome = "wrong"
    else:
        ctx.outcome = "treated"
    return (f"Prescribed {ctx.medicine}. Instructions: {med['how']} "
            "Explain the instructions to the patient in simple words, then say goodbye.")


LOGIC = {
    "record_symptom": lambda ctx, a: record_symptom_logic(ctx, str(a.get("symptom", ""))),
    "record_history": lambda ctx, a: record_history_logic(ctx, str(a.get("item", "")).lower(), str(a.get("value", ""))),
    "examine": lambda ctx, a: examine_logic(ctx),
    "prescribe": lambda ctx, a: prescribe_logic(ctx, str(a.get("medicine", ""))),
}


# ---------- Agent 工具 ----------
@tool
def record_symptom(ctx: RunContextWrapper[ClinicContext], symptom: str) -> str:
    """Write ONE symptom the patient told you on the chart. Call it once for every symptom they mention.

    Args:
        symptom: The symptom in a few English words, as the patient described it, e.g. "fever 38.5" or "sore throat".
    """
    return run_tool(ctx.context, SCENE, "record_symptom", {"symptom": symptom})


@tool
def record_history(ctx: RunContextWrapper[ClinicContext], item: Literal["started", "allergy"], value: str) -> str:
    """Write when the problem started, or the patient's medicine allergies, on the chart.

    Args:
        item: "started" (when the symptoms began) or "allergy" (allergies to medicine).
        value: What the patient said, e.g. "last night" or "penicillin" or "none".
    """
    return run_tool(ctx.context, SCENE, "record_history", {"item": item, "value": value})


@tool
def examine(ctx: RunContextWrapper[ClinicContext]) -> str:
    """Examine the patient (temperature, throat, stomach). Needs at least two recorded symptoms."""
    return run_tool(ctx.context, SCENE, "examine", {})


@tool
def prescribe(ctx: RunContextWrapper[ClinicContext], medicine: Medicine) -> str:
    """Prescribe ONE medicine. Only after you asked about allergies and examined the patient.

    Args:
        medicine: The medicine from the clinic guide.
    """
    return run_tool(ctx.context, SCENE, "prescribe", {"medicine": medicine})


class Clinic(SceneDef):
    id = "clinic"
    icon = "🏥"
    energy_cost = 10
    emergency = True
    player_role = "the patient"
    claims = {
        "examine": re.compile(r"\b(let me (take a (quick )?look|have a look|check|examine|listen)|"
                              r"i'?ll (take a (quick )?look|examine|check you)|i'?m going to (check|examine|take a look))", re.I),
        "record_history": re.compile(r"\b(since )?you('re| are) allergic to|you (have|'ve got) no allergies|"
                                     r"no allergies,? (ok|okay|good|great)", re.I),
        # 實測漏掉「I will prescribe acetaminophen」：開藥前就把用法講出來，其實沒開
        "prescribe": re.compile(r"\b(i('?ll| will) prescribe|i'?m (going to )?prescrib|i (have|'ve) prescribed|"
                                r"here'?s (a|your) prescription|here are the instructions|"
                                r"i('?ll| will| am going to|'m going to) give you (some )?(medicine|ibuprofen|"
                                r"acetaminophen|amoxicillin|azithromycin|oral|a prescription))", re.I),
    }

    def tools(self):
        return [record_symptom, record_history, examine, prescribe]

    def logic(self):
        return LOGIC

    def new_context(self, profile=None) -> ClinicContext:
        ev = profile.data.get("event") if profile is not None else None
        case = dict(ev["case"]) if ev and ev["kind"] == self.id else dict(FIXED_CASE)
        fee = FEE if profile is None else max(0.0, min(FEE, profile.data["money"]))
        return ClinicContext(case=case, fee=fee)

    def brief(self, ctx: ClinicContext) -> str:
        chart = "; ".join(ctx.chart) or "nothing yet"
        lines = [f"Patient chart (only what the patient told you):",
                 f"- Symptoms: {chart}",
                 f"- Started: {ctx.started or 'not asked yet'}",
                 f"- Allergy to medicine: {ctx.allergy or 'NOT ASKED YET'}",
                 f"- Exam: {ILLNESSES[ctx.case['illness']]['exam'] if ctx.examined else 'not done yet'}",
                 f"- Medicine: {ctx.medicine or 'none yet'}"]
        if ctx.examined:
            lines.append(GUIDE)
        if ctx.finished:
            nxt = f"Visit done. Explain how to take {ctx.medicine} if asked, and say goodbye."
        elif len(ctx.chart) < MIN_SYMPTOMS:
            nxt = "Ask how the patient feels and what symptoms they have. Record each symptom."
        elif not ctx.started:
            nxt = "Ask when it started."
        elif not ctx.allergy:
            nxt = "Ask if they have any allergies to medicine."
        elif not ctx.examined:
            nxt = "Tell the patient you will check them, and call examine."
        else:
            nxt = "Explain what it is in simple words and call prescribe with the right medicine."
        lines.append(f"Suggested next step: {nxt}")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def case_card(self, case: dict) -> dict:
        syms = "、".join(SYMPTOMS[s][0] for s in case["symptoms"])
        temp = ILLNESSES[case["illness"]]["temp"]
        fever = f"（量了體溫 {temp} °C）" if "fever" in case["symptoms"] else ""
        allergy = (f"你對{ALLERGY_ZH[case['allergy']]}過敏，吃了會起疹子。一定要讓醫生知道！"
                   if case["allergy"] != "none" else "你沒有對任何藥物過敏。醫生問的時候要清楚回答。")
        words = ", ".join(SYMPTOM_EN[s] for s in case["symptoms"])
        return {"title": "情境卡 · 你的狀況", "button": "情境卡 Case card", "icon": "🗂️", "sections": [
            {"heading": "哪裡不舒服", "text": f"你覺得{syms}{fever}。"},
            {"heading": "什麼時候開始", "text": f"從{ONSETS[case['onset']][0]}開始的。"},
            {"heading": "過敏", "text": allergy},
            {"heading": "可能用到的字", "text": f"{words}, since / started, allergic to, medicine, tablet"},
        ]}

    def snapshot(self, ctx: ClinicContext) -> dict:
        case = ctx.case
        items = [{"label": f"症狀：{SYMPTOMS[s][0]}", "done": s in ctx.matched, "active": False,
                  "note": "✅" if s in ctx.matched else ""} for s in case["symptoms"]]
        items.append({"label": f"什麼時候開始：{ONSETS[case['onset']][0]}", "done": ctx.started_ok,
                      "active": bool(ctx.started) and not ctx.started_ok,
                      "note": "✅" if ctx.started_ok else ("⚠️ 醫生寫的不一樣" if ctx.started else "")})
        a = "沒有過敏" if case["allergy"] == "none" else f"對 {case['allergy']} 過敏"
        items.append({"label": f"過敏：{a}", "done": ctx.allergy_ok, "active": bool(ctx.allergy) and not ctx.allergy_ok,
                      "note": "✅" if ctx.allergy_ok else ("⚠️ 醫生寫的不一樣" if ctx.allergy else "")})
        items.append({"label": "拿到藥", "done": ctx.finished, "active": ctx.examined and not ctx.finished,
                      "note": "💊" if ctx.finished else ""})
        rows = [{"label": "症狀 Symptom", "value": s} for s in ctx.chart]
        rows += [{"label": "開始 Started", "value": ctx.started or "—"},
                 {"label": "過敏 Allergy", "value": ctx.allergy or "—"}]
        if ctx.medicine:
            rows += [{"label": "藥 Medicine", "value": ctx.medicine},
                     {"label": "用法 How to take", "value": MEDS[ctx.medicine]["how"]}]
        return {"objectives": {"title": "要讓醫生知道 Tell the doctor", "items": items},
                "wallet": None,
                "panel": {"title": "病歷 Medical chart", "empty": "", "total": None, "rows": rows},
                "handout": self.case_card(case), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: ClinicContext) -> dict:
        snap = self.snapshot(ctx)["objectives"]["items"]
        items = [{"label": i["label"], "ok": i["done"], "note": ""} for i in snap]
        items[-1]["note"] = ctx.medicine or "—"
        if ctx.outcome == "reaction":
            notes = [f"⚠️ 醫生不知道你對 {ctx.case['allergy']} 過敏，開了 {ctx.medicine}，吃了起疹子。"
                     f"下次要說「I'm allergic to {ctx.case['allergy']}.」"]
        elif ctx.outcome == "wrong":
            notes = ["藥不太對症，好得比較慢。症狀講得越清楚，醫生越容易判斷。"]
        elif ctx.outcome == "treated":
            notes = [f"💊 拿到 {ctx.medicine}：{MEDS[ctx.medicine]['how']}"]
        else:
            notes = ["沒有拿到藥，明天還是會不舒服。"]
        done = sum(i["ok"] for i in items)
        return {"items": items, "completed": done, "total_items": len(items), "outcome": ctx.outcome,
                "summary_line": f"{OUTCOME_ZH[ctx.outcome]}（說清楚 {done}/{len(items)} 項）", "notes": notes}

    def profile_delta(self, ctx: ClinicContext, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "money": -ctx.fee, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), "event_resolved": True}
        tomorrow = {
            "treated": {"note": "😊 吃了藥睡一覺，身體好多了"},
            "wrong": {"energy_penalty": 20, "note": "🤒 藥不太對症，還有點不舒服（體力上限 -20）"},
            "reaction": {"energy_penalty": 30, "note": "🤧 藥物過敏起了疹子（體力上限 -30）"},
            None: {"energy_penalty": events.SICK_PENALTY,
                   "note": f"🤒 沒拿到藥，病還沒好（體力上限 -{events.SICK_PENALTY}）"},
        }[ctx.outcome]
        delta["tomorrow"] = [tomorrow]
        if ctx.outcome == "treated":
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Clinic()
