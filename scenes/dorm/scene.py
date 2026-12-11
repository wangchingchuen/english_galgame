"""宿舍漏水（突發事件）：打電話給宿舍維修，Morgan 寫維修單。和打工一樣沒有工具：維修單由程式從玩家的話解析。

- 宿舍、房號、哪裡漏水、多嚴重、什麼東西弄濕了、水是不是滴到插座旁邊，由 engine/events.py 隨機產生，存在情境卡
- 玩家每講一句，程式解析出宿舍名、房號、地點、嚴重程度、損壞的東西（一句講到兩個地點 = 不確定，不寫入）
- 五欄都有了，Morgan 複誦；玩家說「對」才送出（說了新的資料就更新、再複誦一次）
- 隱藏的一項：情境卡上水滴到延長線旁邊，玩家要自己講出來。講了 → 20 分鐘內來，沒講 → 晚上跳電
- 結果：宿舍或房號錯 = 維修的人找不到房間；講出被弄濕的東西 = 隔天宿舍賠償
"""
import re
from dataclasses import dataclass, field

from ai.npc import NpcReply
from engine.context import SceneContext
from engine.events import DIGIT_WORDS, DORM_HALLS, DORM_PENALTY, LEAK_DAMAGE, LEAK_LEVELS, LEAK_PLACES
from engine.profile import english_delta
from scenes.base import SceneDef

FIELDS = {"hall": ("宿舍", "Building"), "room": ("房號", "Room"), "place": ("哪裡漏水", "Where"),
          "level": ("多嚴重", "How bad"), "damage": ("弄濕的東西", "Damage")}
FIXED_CASE = {"hall": 0, "room": "315", "place": 0, "level": 1, "damage": 1, "outlet": True}
OUTLET = re.compile(r"\b(outlets?|sockets?|plugs?|power strip|extension( cord)?|electric\w*|wires?|cables?|"
                    r"chargers?|power)\b", re.I)
NOTHING = re.compile(r"\b(nothing|no damage|not? (anything|things?)|everything is (ok|okay|fine|dry))\b", re.I)
YES = re.compile(r"\b(yes|yeah|yep|correct|right|that'?s it|exactly|sure)\b", re.I)


def room_numbers(text: str) -> list[str]:
    t = text.lower()
    for w, d in DIGIT_WORDS.items():
        if w != "oh":
            t = re.sub(rf"\b{w}\b", d, t)
    t = re.sub(r"(?<=\d)[\s-]+(?=\d\b)", "", t)
    return re.findall(r"(?<![\d$])\b(\d{3})\b", t)


def which(text: str, table: list, kw_index: int) -> int | None:
    t = text.lower()
    hits = {i for i, row in enumerate(table) if any(k in t for k in row[kw_index])}
    return hits.pop() if len(hits) == 1 else None


def parse(text: str) -> dict:
    """一句話 → 維修單的欄位（只寫確定的）。"""
    found = {}
    t = re.sub(r"\b(not|isn'?t|no)\s+(in\s+|the\s+)?\w+", " ", text.lower())  # "Maple Hall, not Cedar"
    halls = [i for i, h in enumerate(DORM_HALLS) if h.split()[0].lower() in t]
    if len(halls) == 1:
        found["hall"] = halls[0]
    rooms = room_numbers(text)
    if len(set(rooms)) == 1:
        found["room"] = rooms[0]
    # 否定的子句不算："bathroom ceiling, not the pipe under the kitchen sink"、"not a slow drip"
    said = re.sub(r"\b(not|isn'?t|aren'?t|wasn'?t|no)\b[^.,;!?]*", " ", text.lower())
    # 講插座的子句不拿來判斷漏水地點／程度："dripping close to a power strip under my desk"
    leak = " | ".join(c for c in re.split(r"[.,;!?]", said) if not OUTLET.search(c))
    # 更正句以最後一個轉折後面為準："It says the sink and a slow drip, but it's actually the ceiling"
    fixed = re.split(r"\b(?:but|actually|instead|should (?:say|be))\b", leak)[-1]
    for key, table in (("place", LEAK_PLACES), ("level", LEAK_LEVELS)):
        i = which(leak, table, 2)
        if i is None:
            i = which(fixed, table, 2)
        if i is not None:
            found[key] = i
    dmg = which(said, LEAK_DAMAGE, 2)
    if dmg is not None:
        found["damage"] = dmg
    elif NOTHING.search(text):
        found["damage"] = 0
    return found


@dataclass
class DormContext(SceneContext):
    case: dict = field(default_factory=lambda: dict(FIXED_CASE))
    order: dict = field(default_factory=dict)
    outlet_said: bool = False
    read_back: bool = False     # Morgan 已經複誦，等玩家確認
    confirmed: bool = False
    just_confirmed: bool = False
    asked: str = ""

    @property
    def finished(self) -> bool:
        return self.confirmed


def value_en(key: str, v) -> str:
    if v is None:
        return "—"
    if key == "hall":
        return DORM_HALLS[v]
    if key == "room":
        return f"Room {v}"
    table = {"place": LEAK_PLACES, "level": LEAK_LEVELS, "damage": LEAK_DAMAGE}[key]
    return table[v][1]


def truth_zh(case: dict, key: str) -> str:
    if key == "hall":
        return DORM_HALLS[case["hall"]]
    if key == "room":
        return case["room"]
    table = {"place": LEAK_PLACES, "level": LEAK_LEVELS, "damage": LEAK_DAMAGE}[key]
    return table[case[key]][0]


def correct(ctx: DormContext, key: str) -> bool:
    return key in ctx.order and ctx.order[key] == ctx.case[key]


def urgent(ctx: DormContext) -> bool:
    return ctx.outlet_said or ctx.order.get("level") == 1


def arrival(ctx: DormContext) -> str:
    return "in about 20 minutes" if urgent(ctx) else "this afternoon, between 2 and 4"


def work_order_no(ctx: DormContext) -> str:
    return f"W-{ctx.case['room']}{ctx.case['hall'] + 1}"


def handle(ctx: DormContext, text: str) -> None:
    ctx.just_confirmed = False
    new = parse(text)
    if OUTLET.search(text) and not re.search(r"\b(no|not|isn'?t|aren'?t)\b.*\b(outlet|socket|plug|electric)", text, re.I):
        ctx.outlet_said = True
    changed = {k: v for k, v in new.items() if ctx.order.get(k) != v}
    ctx.order.update(new)
    if ctx.read_back and not changed and YES.search(text):
        ctx.confirmed = ctx.just_confirmed = True
        return
    if changed:
        ctx.read_back = False
    if all(k in ctx.order for k in FIELDS) and not ctx.read_back:
        ctx.read_back = True  # 這一輪 Morgan 複誦


class Dorm(SceneDef):
    id = "dorm"
    icon = "💧"
    energy_cost = 10
    emergency = True
    player_role = "the caller"

    def tools(self):
        return []

    def logic(self):
        return {}

    def new_context(self, profile=None) -> DormContext:
        ev = profile.data.get("event") if profile is not None else None
        case = dict(ev["case"]) if ev and ev["kind"] == self.id else dict(FIXED_CASE)
        return DormContext(case=case)

    def before_turn(self, ctx: DormContext, text: str) -> None:
        handle(ctx, text)

    def scripted_reply(self, ctx: DormContext):
        if not ctx.just_confirmed:
            return None
        safety = (" Please unplug the power strip if you can do it safely, and don't touch the wet floor."
                  if ctx.outlet_said else "")
        return NpcReply(line=f"Great, your work order number is {work_order_no(ctx)}. Someone will come {arrival(ctx)}."
                             f"{safety} Bye now!", emotion="happy")

    def brief(self, ctx: DormContext) -> str:
        lines = ["Work order (only what the caller said):"]
        lines += [f"- {FIELDS[k][1]}: {value_en(k, ctx.order.get(k))}" for k in FIELDS]
        if ctx.outlet_said:
            lines.append("- SAFETY: water near electricity! Tell them to stay away from the water and the outlet.")
        missing = [k for k in FIELDS if k not in ctx.order]
        if ctx.confirmed:
            lines.append("The work order is sent. Say goodbye.")
        elif missing:
            ask = {"hall": "which building (residence hall) they live in", "room": "their room number",
                   "place": "where the water is coming from", "level": "how bad it is (a slow drip or a lot of water)",
                   "damage": "if anything got wet or damaged"}
            lines.append(f"Ask the caller {ask[missing[0]]}. One question only.")
        else:
            lines.append(f"Everything is filled. Read the work order back in one or two sentences "
                         f"({', '.join(value_en(k, ctx.order[k]) for k in FIELDS)}) and ask if it is right. "
                         f"Someone can come {arrival(ctx)}.")
        return "\n".join(lines)

    # ---------- 畫面 ----------
    def case_card(self, case: dict) -> dict:
        outlet = "水已經滴到書桌下的延長線旁邊了！" if case["outlet"] else ""
        return {"title": "情境卡 · 宿舍漏水", "button": "情境卡 Case card", "icon": "🗂️", "sections": [
            {"heading": "你住哪裡", "text": f"{DORM_HALLS[case['hall']]}，房號 {case['room']}"},
            {"heading": "發生了什麼", "text": f"{LEAK_PLACES[case['place']][0]}在漏水，{LEAK_LEVELS[case['level']][0]}。{outlet}"},
            {"heading": "有什麼東西弄濕", "text": LEAK_DAMAGE[case["damage"]][0] + "。"},
            {"heading": "可能用到的字", "text": "leak, leaking, dripping, ceiling, pipe, under the sink, window, "
                                          "a lot of water, the floor is wet, power strip, outlet, got wet, "
                                          "room three-one-five"},
        ]}

    def snapshot(self, ctx: DormContext) -> dict:
        items = []
        for k, (zh, _) in FIELDS.items():
            ok, said = correct(ctx, k), k in ctx.order
            items.append({"label": f"{zh}：{truth_zh(ctx.case, k)}", "done": ok, "active": said and not ok,
                          "note": "✅" if ok else ("⚠️ 和情境卡不一樣" if said else "")})
        if ctx.case["outlet"]:
            items.append({"label": "注意安全的事", "done": ctx.outlet_said, "active": False,
                          "note": "✅" if ctx.outlet_said else ""})
        items.append({"label": "確認維修單", "done": ctx.confirmed, "active": ctx.read_back and not ctx.confirmed,
                      "note": work_order_no(ctx) if ctx.confirmed else ""})
        rows = [{"label": f"{zh} {en}", "value": value_en(k, ctx.order.get(k))} for k, (zh, en) in FIELDS.items()]
        if ctx.outlet_said:
            rows.append({"label": "⚡ 安全 Safety", "value": "water near outlet"})
        return {"objectives": {"title": "報修要說的事 Tell Morgan", "items": items}, "wallet": None,
                "panel": {"title": "維修單 Work order", "empty": "", "rows": rows,
                          "total": work_order_no(ctx) if ctx.confirmed else None},
                "handout": self.case_card(ctx.case), "finished": ctx.finished}

    # ---------- 結果 ----------
    def judge(self, ctx: DormContext) -> dict:
        items = [{"label": f"{zh}：{truth_zh(ctx.case, k)}", "ok": correct(ctx, k), "note": value_en(k, ctx.order.get(k))}
                 for k, (zh, _) in FIELDS.items()]
        if ctx.case["outlet"]:
            items.append({"label": "說出水滴到延長線旁邊", "ok": ctx.outlet_said, "note": ""})
        done = sum(i["ok"] for i in items)
        found = correct(ctx, "hall") and correct(ctx, "room")
        notes = []
        if not ctx.confirmed:
            notes.append("維修單沒有送出，今天沒有人來修。")
        elif not found:
            notes.append("🚪 維修的人找不到你的房間（宿舍或房號說錯了），漏水一直到晚上才修好。")
        else:
            notes.append(f"🔧 Morgan {('20 分鐘內就到' if urgent(ctx) else '下午才來')}，漏水修好了。")
        if ctx.case["outlet"] and not ctx.outlet_said:
            notes.append(f"⚡ 晚上延長線泡到水跳電了，整晚沒電（明天體力 -{DORM_PENALTY}）")
        pay = self.compensation(ctx)
        if pay:
            notes.append(f"💵 宿舍會賠償 {LEAK_DAMAGE[ctx.case['damage']][1]} ${pay}（明天入帳）")
        elif ctx.case["damage"] and ctx.confirmed:
            notes.append("沒有說清楚什麼東西弄濕了，宿舍不會賠償。")
        return {"items": items, "completed": done, "total_items": len(items),
                "summary_line": f"維修單寫對 {sum(correct(ctx, k) for k in FIELDS)}/{len(FIELDS)} 欄"
                                + ("" if ctx.confirmed else "（沒有送出）"), "notes": notes}

    def compensation(self, ctx: DormContext) -> int:
        d = ctx.case["damage"]
        return LEAK_DAMAGE[d][3] if ctx.confirmed and d and correct(ctx, "damage") else 0

    def profile_delta(self, ctx: DormContext, outcome, score) -> dict:
        delta = {"energy": -self.energy_cost, "english": english_delta(score),
                 "vocab_new": (score or {}).get("vocab", []), "event_resolved": ctx.confirmed}
        tomorrow = []
        if (pay := self.compensation(ctx)):
            tomorrow.append({"money": pay, "note": f"💵 宿舍賠償 {LEAK_DAMAGE[ctx.case['damage']][1]} ${pay}"})
        if ctx.confirmed and ctx.case["outlet"] and not ctx.outlet_said:
            tomorrow.append({"energy_penalty": DORM_PENALTY, "note": "⚡ 昨晚跳電，沒睡好"})
        if tomorrow:
            delta["tomorrow"] = tomorrow
        if outcome["completed"] == outcome["total_items"]:
            delta["relationships"] = {self.npc: 1}
        return delta


SCENE = Dorm()
