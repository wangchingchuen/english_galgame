"""玩家檔案：貫穿所有場景的英文能力、金錢、體力、人際關係、成績。

由程式更新，不交給 LLM：場景結束時，引擎把「場景結果」和「評分 Agent 的分數」換算成變化量再寫進來。
存在 saves/profile.json（不進版控）。
"""
import json
import threading
from copy import deepcopy
from pathlib import Path

SAVE_DIR = Path(__file__).resolve().parent.parent / "saves"
START_MONEY = 120.0
MAX_ENERGY = 100
STAT_RANGE = (-20, 20)
VOCAB_KEEP = 60

DEFAULT = {
    "day": 1, "money": START_MONEY, "energy": MAX_ENERGY, "max_energy": MAX_ENERGY,
    "english": {"fluency": 0, "politeness": 0, "accuracy": 0},
    "vocab": [], "relationships": {}, "grades": {}, "history": [],
}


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
        return data

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def view(self) -> dict:
        d = deepcopy(self.data)
        d["week"] = (d["day"] - 1) // 7 + 1
        d["vocab"] = d["vocab"][-VOCAB_KEEP:]
        return d

    def reset(self):
        with self._lock:
            self.data = deepcopy(DEFAULT)
            self.save()

    def end_day(self):
        with self._lock:
            self.data["day"] += 1
            self.data["energy"] = self.data["max_energy"]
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
            for name, v in delta.get("relationships", {}).items():
                d["relationships"][name] = d["relationships"].get(name, 0) + v
            for course, pct in delta.get("grade", {}).items():
                d["grades"].setdefault(course, []).append(pct)
            known = {w.lower() for w in d["vocab"]}
            new = []
            for w in delta.get("vocab_new", []):  # 不分大小寫去重，包括同一批裡的重複
                if w.lower() not in known:
                    known.add(w.lower())
                    new.append(w)
            d["vocab"] = (d["vocab"] + new)[-VOCAB_KEEP:]
            delta["vocab_new"] = new
            d["history"].append({"day": d["day"], **record})
            d["history"] = d["history"][-50:]
            self.save()
            return delta


def english_delta(score: dict | None) -> dict:
    """評分 Agent 的 -2..2 分數直接當作能力變化量（已經由評分模組限制範圍）。"""
    if not score:
        return {}
    return {k: score[k] for k in ("fluency", "politeness", "accuracy") if score.get(k)}
