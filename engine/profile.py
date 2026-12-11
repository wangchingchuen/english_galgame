"""玩家檔案：貫穿所有場景的英文能力、金錢、體力、人際關係、成績。

由程式更新，不交給 LLM：場景結束時，引擎把「場景結果」和「評分 Agent 的分數」換算成變化量再寫進來。
存在 saves/profile.json（不進版控）；打包成 exe 時由 launcher.py 用 GALGAME_SAVES 指到使用者的資料夾。
"""
import json
import os
import random
import threading
from copy import deepcopy
from pathlib import Path

from engine import calendar

SAVE_DIR = Path(os.getenv("GALGAME_SAVES") or Path(__file__).resolve().parent.parent / "saves")
START_MONEY = 120.0
MAX_ENERGY = 100
STAT_RANGE = (-200, 200)   # 每項英文能力的範圍（10 週學期實測：±20 第 2 週就到頂，見 ai/semester.py）
REL_WEEK_CAP = 3           # 每個人一週最多加幾點關係（實測：沒有上限時 Sofia 一學期 +53，朋友門檻第 2 週就過了）
VOCAB_KEEP = 60

DEFAULT = {
    "day": 1, "money": START_MONEY, "energy": MAX_ENERGY, "max_energy": MAX_ENERGY,
    "english": {"fluency": 0, "politeness": 0, "accuracy": 0},
    "vocab": [], "relationships": {}, "grades": {}, "history": [],
    "class_weeks": {},  # 第幾週（字串）→ 那週上課最好的成績（engine/calendar.class_score）
    "event": None,      # 今天的突發事件（engine/events.py）
    "tomorrow": [],     # 明天早上要套用的效果：退回的錢、體力上限降低
    "news": [],         # 今天早上的消息，顯示在選單上
    "exam_day": calendar.MIDTERM_DAY,   # 期中考是第幾天（engine/calendar.py）
    "exams": {},        # 課程 → 期中考分數（只考一次）
    "final_day": calendar.FINAL_DAY,    # 期末考是第幾天
    "finals": {},       # 課程 → 期末考分數
    "known": {},        # 角色 → 玩家知道他的哪些事（派對聊到的：home、major、hobby、weekend、第幾週的近況 news1…news10；約會聊到的：dream、feelings）
    "memories": {},     # 角色 → 他記得玩家的事（場景結束時由記憶 Agent 抽出、程式驗證過的句子，ai/memory.py）
    "dates": {},        # 角色 → 約會過幾次
    "romance": None,    # 告白成功：{"partner": 名字, "day": 第幾天}
    "player_name": "",  # 玩家自我介紹時說的名字
    "ending": None,     # 學期結束後的結局（engine/ending.py）
    "rel_week": None,   # 這週每個人加了幾點關係（每週上限 REL_WEEK_CAP）：{"week": 3, "gained": {"Sofia": 2}}
    "loan": None,       # 學生事務處的緊急借款：{"owed": 還欠多少, "amount": 借了多少, "day": 第幾天借的}；每週一還
}
MEMORY_KEEP = 8  # 每個角色最多記得玩家幾件事（舊的先忘）


class Profile:
    def __init__(self, path: Path | None = None):
        self.path = path or SAVE_DIR / "profile.json"
        self._lock = threading.Lock()
        self.data = self._load()

    def _load(self) -> dict:
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return deepcopy(DEFAULT)
        data = deepcopy(DEFAULT)
        data.update(saved)  # 舊存檔缺的欄位用預設值補上
        old = "class_weeks" not in saved   # 兩週學期的舊存檔：考試日照 10 週重排（還沒考的才排）
        if "exam_day" not in saved or (old and not calendar.exam_taken(data, "midterm")):
            data["exam_day"] = max(calendar.MIDTERM_DAY, data["day"] + 2)   # 不要一載入就錯過
        if "final_day" not in saved or (old and not calendar.exam_taken(data, "final")):
            data["final_day"] = max(calendar.FINAL_DAY, data["exam_day"] + 7)   # 期末考至少在期中考一週後
        return data

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def view(self) -> dict:
        d = deepcopy(self.data)
        d["week"] = calendar.week(d["day"])
        d["date"] = calendar.date_label(d["day"])
        d["exam"] = calendar.next_exam(d)
        d["report"] = calendar.report(d)
        d["timetable"] = calendar.timetable(d)
        d["days_left"] = calendar.days_left(d)
        from engine import events
        d["bill"] = events.next_bill(d)
        d["vocab"] = d["vocab"][-VOCAB_KEEP:]
        if d.get("event"):  # 情境卡的細節只在場景裡給
            d["event"] = {k: v for k, v in d["event"].items() if k != "case"}
        d.pop("tomorrow", None)
        return d

    def reset(self):
        with self._lock:
            self.data = deepcopy(DEFAULT)
            self.save()

    def end_day(self, rng: random.Random | None = None, chance: float | None = None):
        from engine import events
        with self._lock:
            if self.data.get("ending"):  # 學期已經結束：只能開新遊戲
                return
            closing = calendar.close_day(self.data)
            if self.data["day"] >= calendar.SEMESTER_DAYS:  # 學期最後一天晚上：結局
                from engine import ending
                self.data["ending"] = ending.compute(self.data)
                self.data["news"] = closing
                self.save()
                return
            self.data["day"] += 1
            kw = {} if chance is None else {"chance": chance}
            self.data["news"] = closing + events.new_day(self.data, rng or random.Random(), **kw)
            self.save()

    def set_letter(self, letter: dict | None):
        with self._lock:
            if self.data.get("ending"):
                self.data["ending"]["letter"] = letter
                self.save()

    def trigger_event(self, kind: str, rng: random.Random | None = None):
        """測試用：直接觸發一個突發事件。"""
        from engine import events
        with self._lock:
            self.data["event"] = ev = events.make_event(kind, rng or random.Random(), self.data["money"])
            if kind == "police":
                self.data["money"] = round(self.data["money"] - ev["case"]["cash"], 2)
            self.data["news"] = [f"{ev['icon']} {ev['title']}"]
            self.save()

    def can_afford(self, energy_cost: int) -> bool:
        return self.data["energy"] >= energy_cost

    def apply(self, delta: dict, record: dict) -> dict:
        """套用場景結束的變化量。delta 的格式見 docs/protocol.md 的 profile_delta。"""
        with self._lock:
            d = self.data
            d["money"] = round(d["money"] + delta.get("money", 0), 2)
            d["energy"] = max(0, min(d["max_energy"], d["energy"] + delta.get("energy", 0)))
            lo, hi = STAT_RANGE
            for k, v in delta.get("english", {}).items():
                d["english"][k] = max(lo, min(hi, d["english"].get(k, 0) + v))
            wk = calendar.week(d["day"])
            if (d.get("rel_week") or {}).get("week") != wk:
                d["rel_week"] = {"week": wk, "gained": {}}
            gained = d["rel_week"]["gained"]
            applied = {}
            for name, v in delta.get("relationships", {}).items():
                if v > 0:   # 這週已經加到上限：多的不算
                    v = max(0, min(v, REL_WEEK_CAP - gained.get(name, 0)))
                    gained[name] = gained.get(name, 0) + v
                d["relationships"][name] = d["relationships"].get(name, 0) + v
                applied[name] = v
            if "relationships" in delta:
                delta["relationships"] = applied
            for course, pct in delta.get("grade", {}).items():
                d["grades"].setdefault(course, []).append(pct)
                if course == calendar.COURSE:   # 這週最好的一次
                    wk = str(delta.get("class_week") or calendar.week(d["day"]))
                    weeks = d.setdefault("class_weeks", {})
                    weeks[wk] = max(weeks.get(wk, 0), pct)
            for course, pct in delta.get("exam", {}).items():
                d["exams"][course] = pct
            for course, pct in delta.get("final", {}).items():
                d["finals"][course] = pct
            for name, cats in delta.get("known", {}).items():
                have = d.setdefault("known", {}).setdefault(name, [])
                have += [c for c in cats if c not in have]
            for name, facts in delta.get("memories", {}).items():
                have = d.setdefault("memories", {}).setdefault(name, [])
                have += [f for f in facts if f.lower() not in {h.lower() for h in have}]
                d["memories"][name] = have[-MEMORY_KEEP:]
            for name, n in delta.get("dates", {}).items():
                d.setdefault("dates", {})[name] = d["dates"].get(name, 0) + n
            if delta.get("romance"):
                d["romance"] = delta["romance"]
            if delta.get("loan"):
                d["loan"] = {**delta["loan"], "day": d["day"]}
            if delta.get("player_name"):
                d["player_name"] = delta["player_name"]
            known = {w.lower() for w in d["vocab"]}
            new = []
            for w in delta.get("vocab_new", []):  # 不分大小寫去重，包括同一批裡的重複
                if w.lower() not in known:
                    known.add(w.lower())
                    new.append(w)
            d["vocab"] = (d["vocab"] + new)[-VOCAB_KEEP:]
            delta["vocab_new"] = new
            if delta.get("event_resolved"):
                d["event"] = None
            d["tomorrow"] = d.get("tomorrow", []) + delta.get("tomorrow", [])
            d["history"].append({"day": d["day"], **record})
            d["history"] = d["history"][-50:]
            self.save()
            return delta


def english_delta(score: dict | None) -> dict:
    """評分 Agent 的 -2..2 分數直接當作能力變化量（已經由評分模組限制範圍）。"""
    if not score:
        return {}
    return {k: score[k] for k in ("fluency", "politeness", "accuracy") if score.get(k)}
