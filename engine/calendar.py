"""學期行事曆：第幾週星期幾、每週的課表、期中考和期末考在哪一天、ENV 101 的總成績、學期最後一天。

第 1 天是第 1 週的星期一，學期有 10 週（第 70 天星期日結束，那天晚上看結局，engine/ending.py）。
每週上一個單元（scenes/classroom/units.py）；第 5 週星期五期中考、第 10 週星期五期末考，那兩週上課是複習。
課表（SCHEDULE）：上課一、三，小組討論二、四，打工週一到週六，派對五、六，約會六、日；不在表上的場景每天都行。考試日存在玩家檔案（exam_day、final_day）；錯過考試，那一天結束時記 0 分。
用法（測試用）：python -m engine.calendar exam|final   → 把今天設成考試日
"""
import os
import sys

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
WEEKDAYS_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKS = 10
MIDTERM_DAY = int(os.getenv("MIDTERM_DAY", "33"))  # 第 5 週星期五
FINAL_DAY = int(os.getenv("FINAL_DAY", "68"))      # 第 10 週星期五
SEMESTER_DAYS = int(os.getenv("SEMESTER_DAYS", str(WEEKS * 7)))  # 學期最後一天（第 10 週星期日）
SCHEDULE_ON = os.getenv("SCHEDULE", "on") != "off"     # 測試或想自由玩：SCHEDULE=off 不限制星期幾
SCHEDULE = {"classroom": (0, 2), "groupwork": (1, 3), "cafe": (0, 1, 2, 3, 4, 5), "party": (4, 5), "date": (5, 6)}
WEEKDAYS_SHORT = ["一", "二", "三", "四", "五", "六", "日"]
COURSE = "ENV 101"
CLASS_WEIGHT, EXAM_WEIGHT = 0.4, 0.6                # 還沒考期末：上課 40% + 期中 60%
FINAL_WEIGHTS = (0.3, 0.3, 0.4)                     # 考完期末：上課 30% + 期中 30% + 期末 40%

# 考試種類 → (考試日欄位, 分數欄位, 名稱)
EXAMS = {"midterm": ("exam_day", "exams", "期中口說考"), "final": ("final_day", "finals", "期末口說考")}


def weekday(day: int) -> int:
    return (day - 1) % 7


def week(day: int) -> int:
    return (day - 1) // 7 + 1


def date_label(day: int) -> str:
    return f"第 {week(day)} 週 {WEEKDAYS[weekday(day)]}"


def on_schedule(scene_id: str, day: int) -> bool:
    return not SCHEDULE_ON or scene_id not in SCHEDULE or weekday(day) in SCHEDULE[scene_id]


def days_label(scene_id: str) -> str:
    """「一、三」；每天都可以 → 空字串。"""
    if scene_id not in SCHEDULE or not SCHEDULE_ON:
        return ""
    return "、".join(WEEKDAYS_SHORT[d] for d in SCHEDULE[scene_id])


def timetable(data: dict) -> list[dict]:
    """這一週的課表（給選單）：每天有哪些固定的場景、考試、是不是今天、是不是學期最後一天。"""
    day = data["day"]
    start = day - weekday(day)
    out = []
    for d in range(start, start + 7):
        exam = next((EXAMS[k][2] for k in EXAMS if data.get(EXAMS[k][0]) == d), None)
        out.append({"day": d, "label": WEEKDAYS_SHORT[weekday(d)], "today": d == day, "past": d < day,
                    "scenes": [sid for sid, wd in SCHEDULE.items() if weekday(d) in wd] if SCHEDULE_ON else [],
                    "exam": exam, "last": d == SEMESTER_DAYS, "after": d > SEMESTER_DAYS})
    return out


def days_left(data: dict) -> int:
    return SEMESTER_DAYS - data["day"]


def exam_taken(data: dict, kind: str = "midterm") -> bool:
    return COURSE in data.get(EXAMS[kind][1], {})


def exam_status(data: dict, kind: str = "midterm") -> dict:
    """給畫面：考試日、還有幾天、考了沒。"""
    day_key, score_key, name = EXAMS[kind]
    d, e = data["day"], data[day_key]
    return {"kind": kind, "name": name, "course": COURSE, "day": e, "label": date_label(e), "in_days": e - d,
            "taken": exam_taken(data, kind), "score": data.get(score_key, {}).get(COURSE)}


def next_exam(data: dict) -> dict | None:
    """選單上的倒數：還沒考、還沒過的最近一場考試。"""
    for kind in EXAMS:
        st = exam_status(data, kind)
        if not st["taken"] and st["in_days"] >= 0:
            return st
    return None


def close_day(data: dict) -> list[str]:
    """一天結束時：今天是考試日卻沒考 → 0 分。回傳早上的消息。"""
    news = []
    for kind, (day_key, score_key, name) in EXAMS.items():
        if data["day"] == data[day_key] and not exam_taken(data, kind):
            data.setdefault(score_key, {})[COURSE] = 0
            news.append(f"❌ 昨天錯過了 {COURSE} {name}，記 0 分")
    return news


def class_score(data: dict) -> int | None:
    """上課成績：每週取最好的一次（上課或小組討論），再平均有上課的那幾週。
    舊存檔沒有 class_weeks：取所有紀錄裡最好的一次。"""
    weeks = data.get("class_weeks") or {}
    if weeks:
        return round(sum(weeks.values()) / len(weeks))
    classes = data.get("grades", {}).get(COURSE, [])
    return max(classes) if classes else None


def report(data: dict) -> dict:
    """成績單：上課 = 每週最好的一次的平均。總成績：考完期末 = 上課 30% + 期中 30% + 期末 40%；
    只考了期中 = 上課 40% + 期中 60%；還沒考期中就不算總成績。"""
    out = {}
    classes = data.get("grades", {}).get(COURSE, [])
    mid = data.get("exams", {}).get(COURSE)
    fin = data.get("finals", {}).get(COURSE)
    if classes or mid is not None or fin is not None:
        cls = class_score(data) or 0
        if fin is not None:
            a, b, c = FINAL_WEIGHTS
            total = round(cls * a + (mid or 0) * b + fin * c)
        elif mid is not None:
            total = round(cls * CLASS_WEIGHT + mid * EXAM_WEIGHT)
        else:
            total = None
        out[COURSE] = {"class": cls if classes else None, "weeks": len(data.get("class_weeks") or {}), "midterm": mid, "final": fin, "total": total,
                       "letter": letter(total) if total is not None else None}
    return out


def letter(pct: int) -> str:
    for cut, g in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if pct >= cut:
            return g
    return "F"


if __name__ == "__main__":
    from engine.profile import Profile
    kinds = {"exam": "midterm", "final": "final"}
    if len(sys.argv) != 2 or sys.argv[1] not in kinds:
        sys.exit("用法：python -m engine.calendar exam|final")
    kind = kinds[sys.argv[1]]
    day_key, score_key, name = EXAMS[kind]
    p = Profile()
    p.data[day_key] = p.data["day"]
    p.data.get(score_key, {}).pop(COURSE, None)
    p.save()
    print(f"今天（{date_label(p.data['day'])}）就是{name}")
