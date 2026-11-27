"""學期行事曆（簡單版）：第幾週星期幾、期中考在哪一天、ENV 101 的總成績。

第 1 天是第 1 週的星期一。考試日存在玩家檔案的 exam_day；錯過考試，那一天結束時記 0 分。
用法（測試用）：python -m engine.calendar exam   → 把今天設成考試日
"""
import os
import sys

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
WEEKDAYS_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MIDTERM_DAY = int(os.getenv("MIDTERM_DAY", "5"))   # 第 1 週星期五
COURSE = "ENV 101"
CLASS_WEIGHT, EXAM_WEIGHT = 0.4, 0.6


def weekday(day: int) -> int:
    return (day - 1) % 7


def week(day: int) -> int:
    return (day - 1) // 7 + 1


def date_label(day: int) -> str:
    return f"第 {week(day)} 週 {WEEKDAYS[weekday(day)]}"


def exam_taken(data: dict) -> bool:
    return COURSE in data.get("exams", {})


def exam_status(data: dict) -> dict:
    """給畫面：考試日、還有幾天、考了沒。"""
    d, e = data["day"], data["exam_day"]
    return {"course": COURSE, "day": e, "label": date_label(e), "in_days": e - d,
            "taken": exam_taken(data), "score": data.get("exams", {}).get(COURSE)}


def close_day(data: dict) -> list[str]:
    """一天結束時：今天是考試日卻沒考 → 0 分。回傳早上的消息。"""
    if data["day"] == data["exam_day"] and not exam_taken(data):
        data.setdefault("exams", {})[COURSE] = 0
        return [f"❌ 昨天錯過了 {COURSE} 期中考，期中考 0 分"]
    return []


def report(data: dict) -> dict:
    """成績單：上課取最好的一次，期中考一次。總成績 = 上課 40% + 期中考 60%（還沒考就不算總成績）。"""
    out = {}
    classes = data.get("grades", {}).get(COURSE, [])
    exam = data.get("exams", {}).get(COURSE)
    if classes or exam is not None:
        cls = max(classes) if classes else 0
        total = round(cls * CLASS_WEIGHT + exam * EXAM_WEIGHT) if exam is not None else None
        out[COURSE] = {"class": cls if classes else None, "midterm": exam, "total": total,
                       "letter": letter(total) if total is not None else None}
    return out


def letter(pct: int) -> str:
    for cut, g in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if pct >= cut:
            return g
    return "F"


if __name__ == "__main__":
    from engine.profile import Profile
    if sys.argv[1:] != ["exam"]:
        sys.exit("用法：python -m engine.calendar exam")
    p = Profile()
    p.data["exam_day"] = p.data["day"]
    p.data.get("exams", {}).pop(COURSE, None)
    p.save()
    print(f"今天（{date_label(p.data['day'])}）就是期中考")
