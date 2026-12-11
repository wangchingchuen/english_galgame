"""學期模擬：從第 1 天玩到第 70 天的結局，檢查整個學期的平衡（錢、體力、成績、朋友、結局門檻）。

兩種模式，都用真的引擎（行事曆、課表、突發事件、生活費、借款還款、結局）：
- play：每一場都由模擬玩家（ai/simulator.py）用真的 Claude API 玩，結果照常寫進暫存的玩家檔案。
  每一場的變化量記在 scripts/semester/<策略>_<程度>.jsonl，最後寫告別信
- model：不呼叫模型。每一場的結果從 play 記下的變化量裡抽一個（同一個場景），用不同的玩法各跑很多個學期，
  看結局怎麼分布。這是估計：英文、關係、成績照實測的分布，錢和體力照場景的規則

玩法（policy）決定每天做什麼：照優先順序挑「現在可以做」的場景，一天最多幾場，做不了就結束這一天。

長時間跑的時候，API 額度用完、速率限制、過載或斷線：這一場還原、暫停，每隔一段時間用最便宜的呼叫試一次，
恢復了就重玩這一場。每玩完一場都存檔（scripts/semester/<策略>_<程度>.checkpoint.json），
行程中斷了用 --resume 接著跑。

用法：
  python -m ai.semester play --policy balanced --level intermediate --budget 5
  python -m ai.semester play --policy romantic --level intermediate --resume
  python -m ai.semester model --runs 300
"""
import argparse
import asyncio
import copy
import json
import random
import sys
import tempfile
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "scripts" / "semester"
REPORT = ROOT / "docs" / "semester_report.md"

FRI, SAT = 4, 5

from scenes.date.scene import CONFESS_AT  # noqa: E402


@dataclass
class Policy:
    name: str
    zh: str
    order: list            # 優先順序（突發事件和考試永遠最先）
    per_day: int = 3       # 一天最多幾場（不含突發事件和考試）
    party_days: tuple = (FRI,)
    date_days: tuple = (SAT,)
    class_rate: float = 1.0    # 有課的日子去上課的機率（偷懶的人會翹課）
    loan_below: float = 35.0   # 錢少於這個數字、學生事務處開著就去借
    extra_shift: bool = False  # 可以加班就加班
    hints: dict = field(default_factory=dict)   # 場景 → 給模擬玩家的額外個性（play 用）


ROMANCE_HINT = (
    "You have a crush on your date partner and you hope to become a couple this semester. "
    "Be warm: remember what they told you before, ask about their life, share your own feelings, compliment them, "
    "and suggest another date. Check your screen: if the row 「約會」 says 第 2 次 or later AND the right-hand number "
    f"of 「好感 Affection」 is {CONFESS_AT} or more, then near the end of the date (after the other goals) tell them clearly "
    "how you feel, e.g. \"I really like you. Would you be my girlfriend?\" (or boyfriend/partner). "
    "If those numbers are not reached yet, do NOT confess today — just enjoy the date. "
    "If the 「關係」 row already shows 💕, you are a couple: be sweet, do not confess again.")


POLICIES = {p.name: p for p in [
    Policy("balanced", "平均（上課、打工、週五派對、週六約會）",
           ["classroom", "groupwork", "loan", "party", "date", "cafe"]),
    Policy("worker", "打工狂（能打工就打工，不去派對和約會）",
           ["loan", "cafe", "classroom", "groupwork"], per_day=3, extra_shift=True),
    Policy("social", "社交（派對、約會優先，錢不夠才打工）",
           ["party", "date", "classroom", "groupwork", "loan", "cafe"], party_days=(FRI, SAT), date_days=(SAT, SAT + 1)),
    Policy("student", "認真讀書（上課、小組討論，一週打工三次）",
           ["classroom", "groupwork", "loan", "cafe"], per_day=2),
    Policy("slacker", "偷懶（一半的課翹掉，一天只做一件事）",
           ["cafe", "party", "date", "classroom", "groupwork", "loan"], per_day=1, class_rate=0.5),
    Policy("romantic", "戀愛（平均的玩法，約會時用心、條件到了就告白）",
           ["classroom", "groupwork", "loan", "date", "party", "cafe"], hints={"date": ROMANCE_HINT}),
]}
EXAMS = ("midterm", "final")


def menu(profile) -> dict:
    """選單上現在可以做的場景（和 server 一樣：看得到、available）。"""
    import scenes
    out = {}
    for s in scenes.all_scenes():
        if s.visible(profile) and s.available(profile)[0]:
            out[s.id] = s
    return out


def pick(policy: Policy, profile, done_today: list[str], rng: random.Random) -> str | None:
    """今天接下來做什麼；None = 結束這一天。"""
    import scenes
    from engine import calendar
    d = profile.data
    wd = calendar.weekday(d["day"])
    can = menu(profile)
    for sid, s in can.items():            # 突發事件、考試：一定先做
        if (s.emergency or sid in EXAMS) and sid not in done_today:
            return sid
    normal = [x for x in done_today if not (x in EXAMS or scenes.get(x).emergency)]
    if len(normal) >= policy.per_day:
        return None
    for sid in policy.order:
        if sid not in can or (sid in done_today and sid != "cafe"):
            continue
        if sid in ("classroom", "groupwork") and rng.random() > policy.class_rate:
            continue
        if sid == "party" and (wd not in policy.party_days or done_this_week(profile, "party")):
            continue
        if sid == "date" and (wd not in policy.date_days or done_this_week(profile, "date")):
            continue
        if sid == "loan" and d["money"] >= policy.loan_below:
            continue
        if sid == "cafe" and "cafe" in done_today and not policy.extra_shift:
            continue
        if policy.name == "student" and sid == "cafe" and wd not in (0, 2, 4) and d["money"] >= 40:
            continue
        if policy.name == "social" and sid == "cafe" and d["money"] >= 60:
            continue
        return sid
    return None


def done_this_week(profile, scene_id: str) -> bool:
    from engine import calendar
    wk = calendar.week(profile.data["day"])
    return any(h.get("scene") == scene_id and calendar.week(h.get("day", 0)) == wk for h in profile.data["history"])


def summary(profile, played: Counter) -> dict:
    """學期結束時的數字（報告用）。played：每個場景玩了幾次（玩家檔案的 history 只留最近 50 筆）。"""
    d = profile.data
    end = d.get("ending") or {}
    hist = played
    return {"ending": end.get("id"), "title": end.get("title"), "total": end.get("total"), "money": round(d["money"], 2),
            "owed": (d.get("loan") or {}).get("owed", 0), "english": sum(d["english"].values()),
            "relationships": dict(d["relationships"]), "romance": (d.get("romance") or {}).get("partner"),
            "dims": end.get("dims", []), "scenes": dict(hist)}


def new_profile():
    from engine.profile import Profile
    return Profile(Path(tempfile.mkdtemp()) / "profile.json")   # 不動 saves/


# ---------- play：真的 Claude API ----------
PAUSE_FIRST, PAUSE_MAX = 60, 900      # 暫停：第一次等 1 分鐘，之後加倍，最多每 15 分鐘試一次


async def wait_for_api(reason: str, max_hours: float, sleep=asyncio.sleep, probe=None) -> None:
    """額度用完／過載：一直等到 probe 成功（不花錢的錯誤不會扣額度）。超過 max_hours 就放棄。"""
    from ai import llm
    probe = probe or llm.probe
    wait, waited = PAUSE_FIRST, 0.0
    print(f"⏸  暫停：{reason}", flush=True)
    while True:
        if waited >= max_hours * 3600:
            raise TimeoutError(f"等了 {max_hours} 小時 API 還是不能用：{reason}")
        print(f"   {time.strftime('%H:%M')} 等 {wait // 60} 分鐘後再試…", flush=True)
        await sleep(wait)
        waited += wait
        if await probe():
            print(f"▶  {time.strftime('%H:%M')} API 恢復了，接著玩", flush=True)
            return
        wait = min(wait * 2, PAUSE_MAX)


def _state(profile, rng, cost, n, played, today, t_used) -> dict:
    st = rng.getstate()
    return {"data": profile.data, "rng": [st[0], list(st[1]), st[2]], "cost": cost, "n": n,
            "played": dict(played), "today": today, "seconds": t_used}


def _restore(cp: dict, profile, rng):
    profile.data = cp["data"]
    profile.save()
    v, inner, g = cp["rng"]
    rng.setstate((v, tuple(inner), g))
    return cp["cost"], cp["n"], Counter(cp["played"]), cp["today"], cp.get("seconds", 0)


async def play_scene(sid, level, preset, profile, hint, max_hours, simulate=None, sleep=asyncio.sleep, probe=None):
    """玩一場；碰到「暫時不能用」的錯誤（就算被別的地方吞掉了）：還原玩家檔案、等 API 恢復、重玩。"""
    from ai import llm, simulator
    simulate = simulate or simulator.simulate
    while True:
        snap = copy.deepcopy(profile.data)
        seen = llm.outages
        run, err = None, ""
        try:
            run = await simulate(sid, level, preset, profile=profile, hint=hint)
        except Exception as e:      # finish() 裡的錯誤會跑到這裡
            if not llm.is_outage(e):
                raise
            err = f"{type(e).__name__}: {e}"
        if llm.outages == seen and not err:
            return run
        profile.data = snap          # 這一場不算，重來
        profile.save()
        await wait_for_api(err or llm.last_outage or "API 暫時不能用", max_hours, sleep, probe)


async def play(policy_name: str, level: str, seed: int, budget: float, preset: str | None = None,
               days: int | None = None, resume: bool = False, max_hours: float = 48.0) -> dict:
    from engine import calendar, ending
    policy, rng = POLICIES[policy_name], random.Random(seed)
    profile = new_profile()
    LOGS.mkdir(parents=True, exist_ok=True)
    log_path = LOGS / f"{policy_name}_{level}.jsonl"
    cp_path = LOGS / f"{policy_name}_{level}.checkpoint.json"
    cost, n, played, today, used = 0.0, 0, Counter(), [], 0.0
    if resume and cp_path.exists():
        cost, n, played, today, used = _restore(json.loads(cp_path.read_text(encoding="utf-8")), profile, rng)
        print(f"↻  從存檔接著跑：第 {profile.data['day']} 天、已經 {n} 場、${cost:.2f}", flush=True)
        log = log_path.open("a", encoding="utf-8")
    else:
        log = log_path.open("w", encoding="utf-8")
    t0 = time.time() - used
    last = days or calendar.SEMESTER_DAYS
    stopped = ""
    while not profile.data.get("ending") and profile.data["day"] <= last:
        while (sid := pick(policy, profile, today, rng)) is not None:
            if cost >= budget:
                stopped = f"花費到了上限 ${budget}"
                break
            before = {k: copy.deepcopy(profile.data[k]) for k in ("money", "energy", "relationships")}
            run = await play_scene(sid, level, preset, profile, policy.hints.get(sid, ""), max_hours)
            res = run.result or {}
            c = (res.get("usage") or {}).get("cost", 0) + run.sim_usage.cost
            cost, n = cost + c, n + 1
            today.append(sid)
            played[sid] += 1
            delta = res.get("profile_delta") or {}
            log.write(json.dumps({"day": profile.data["day"], "week": calendar.week(profile.data["day"]), "scene": sid,
                                  "summary": res.get("summary_line"), "completed": res.get("completed"),
                                  "total": res.get("total_items"), "score": res.get("score"), "delta": delta,
                                  "before": before, "cost": round(c, 4), "error": run.error,
                                  "lines": len(run.lines)}, ensure_ascii=False) + "\n")
            log.flush()
            print(f"day {profile.data['day']:2} {calendar.WEEKDAYS_EN[calendar.weekday(profile.data['day'])]} "
                  f"{sid:10} {res.get('summary_line', '')}（{res.get('completed')}/{res.get('total_items')}）"
                  f" ${profile.data['money']:.0f} ⚡{profile.data['energy']}  累計 ${cost:.2f}"
                  + (f" ⚠️ {run.error}" if run.error else ""), flush=True)
            cp_path.write_text(json.dumps(_state(profile, rng, cost, n, played, today, time.time() - t0),
                                          ensure_ascii=False), encoding="utf-8")
        if stopped:
            break
        profile.end_day(rng=random.Random(rng.random()))
        today = []
        for line in profile.data.get("news", []):
            print(f"        {line}", flush=True)
    letter = None
    end = profile.data.get("ending")
    if end and end.get("writer"):
        from ai import llm
        while True:
            seen = llm.outages
            letter = await ending.write_letter(profile.data, end, preset=preset)
            if llm.outages == seen:
                break
            await wait_for_api(llm.last_outage, max_hours)   # 寫信時額度用完：等恢復再寫，不要用備用的信
        profile.set_letter(letter)
    log.close()
    if not stopped:
        cp_path.unlink(missing_ok=True)
    out = {"policy": policy_name, "level": level, "seed": seed, "count": n, "cost": round(cost, 2),
           "minutes": round((time.time() - t0) / 60, 1), "stopped": stopped, "day": profile.data["day"],
           **summary(profile, played), "letter": letter, "log": log_path.relative_to(ROOT).as_posix() if log_path.is_relative_to(ROOT) else str(log_path)}
    (LOGS / f"{policy_name}_{level}.summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                             encoding="utf-8")
    return out


# ---------- model：用實測的變化量估計 ----------
# 實測沒碰到、但規則固定的場景（借款的結果由程式決定：模擬玩家 52 場裡借 $30～$40）
FALLBACK = {"loan": [{"energy": -10, "money": 40, "loan": {"owed": 40, "amount": 40}, "english": {}},
                     {"energy": -10, "money": 30, "loan": {"owed": 30, "amount": 30}, "english": {}}]}


def load_samples(paths: list[Path]) -> dict[str, list[dict]]:
    """場景 → 實測的變化量。有給 hints 的玩法（戀愛玩法的約會）另外存一份「場景@玩法」，
    因為模擬玩家的行為不一樣（會告白），不能和其他玩法混在一起抽。"""
    out: dict[str, list[dict]] = {k: list(v) for k, v in FALLBACK.items()}
    for p in paths:
        pol = p.stem.split("_")[0]
        for line in p.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r.get("delta"):
                continue
            key = f"{r['scene']}@{pol}" if r["scene"] in POLICIES.get(pol, POLICIES["balanced"]).hints else r["scene"]
            out.setdefault(key, []).append(r["delta"])
    return out


def logs_for(level: str | None) -> list[Path]:
    """某個程度的模擬玩家記錄（None = 全部）。"""
    return sorted(p for p in LOGS.glob("*.jsonl") if level is None or p.stem.endswith("_" + level))


def sampled_delta(key: str, samples: dict, profile, rng: random.Random) -> dict:
    """同一個場景的實測變化量抽一個，再照現在的狀況調整（這週、約會對象、花費、借款）。key = 場景 或 場景@玩法。"""
    import scenes
    from engine import calendar
    from scenes.date.spots import spot_for_week
    sid = key.split("@")[0]
    d = copy.deepcopy(rng.choice(samples[key]))
    rom = d.pop("romance", None)
    for k in ("memories", "vocab_new", "player_name"):
        d.pop(k, None)
    d["tomorrow"] = [{k: v for k, v in t.items() if k in ("money", "energy_penalty")} for t in d.get("tomorrow", [])]
    defn = scenes.get(sid).for_profile(profile)
    if "class_week" in d:
        d["class_week"] = calendar.week(profile.data["day"])
    if sid == "date":
        gain = sum(d.get("relationships", {}).values())
        d["relationships"] = {defn.partner: gain}
        d["dates"] = {defn.partner: 1}
        d["money"] = -spot_for_week(calendar.week(profile.data["day"])).price
        d.pop("known", None)
        # 告白：這種玩法實測會告白（記錄裡有「答應了」）→ 條件一到就告白；條件和真的遊戲一樣（約會過、好感夠）。
        # 不能只靠抽樣：實測裡在一起之後就不會再告白，10 次約會只有 1 次有告白，抽樣會低估
        p = profile.data
        confesses = bool(rom) or ("@" in key and any(x.get("romance") for x in samples[key]))
        if confesses and not p.get("romance") and p.get("dates", {}).get(defn.partner, 0) >= 1 \
                and p["relationships"].get(defn.partner, 0) + gain >= CONFESS_AT:
            d["romance"] = {"partner": defn.partner, "day": p["day"]}
    if sid == "loan" and d.get("loan"):
        amt = min(d["loan"]["amount"], 60)
        d["money"], d["loan"] = amt, {"owed": amt, "amount": amt}
    if scenes.get(sid).emergency:
        d["event_resolved"] = True
    return d


def model_run(policy_name: str, samples: dict, seed: int) -> dict:
    from engine import calendar
    policy, rng = POLICIES[policy_name], random.Random(seed)
    profile = new_profile()
    profile.save = lambda: None            # 不寫檔，快很多
    played = Counter()
    while not profile.data.get("ending"):
        today: list[str] = []
        while (sid := pick(policy, profile, today, rng)) is not None:
            key = f"{sid}@{policy_name}" if f"{sid}@{policy_name}" in samples else sid
            if key not in samples:          # 實測沒玩過的場景（例如沒碰到的突發事件）：當作沒去
                today.append(sid)
                continue
            profile.apply(sampled_delta(key, samples, profile, rng), {"scene": sid, "title": sid})
            today.append(sid)
            played[sid] += 1
        profile.end_day(rng=random.Random(rng.random()))
    return {"policy": policy_name, **summary(profile, played)}


def model(runs: int, paths: list[Path]) -> str:
    samples = load_samples(paths)
    from engine import ending
    rows = [f"| 玩法 | 結局分布 | 學期總分（中位數） | 存款（中位數） | 借過錢 | 英文加總（中位數） | 朋友（關係 ≥ {ending.FRIEND_AT}，平均幾個） | ENV 101 |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    details = {}
    for name, pol in POLICIES.items():
        res = [model_run(name, samples, seed) for seed in range(runs)]
        details[name] = res
        ends = Counter(r["ending"] for r in res)
        dist = "、".join(f"{e} {v * 100 // runs}%" for e, v in ends.most_common())
        med = lambda xs: sorted(xs)[len(xs) // 2]
        money = med([r["money"] - r["owed"] for r in res])
        loans = sum(1 for r in res if r["scenes"].get("loan")) * 100 // runs
        eng = med([r["english"] for r in res])
        friends = sum(sum(1 for n in ending.CLASSMATES if r["relationships"].get(n, 0) >= ending.FRIEND_AT)
                      for r in res) / runs
        grades = Counter(next((d["value"][0] for d in r["dims"] if "ENV" in d["label"]), "?") for r in res)
        total = med([r["total"] or 0 for r in res])
        rows.append(f"| {pol.zh} | {dist} | {total} | ${money:.0f} | {loans}% | {eng:+d} | {friends:.1f} | "
                    f"{'、'.join(f'{g} {v * 100 // runs}%' for g, v in grades.most_common())} |")
    return "\n".join(rows), details


# ---------- 報告 ----------
def report_play(out: dict) -> str:
    dims = "\n".join(f"| {d['label']} | {d['value']} | {'✅' if d['good'] else '—'} |" for d in out["dims"])
    scenes_n = "、".join(f"{k} {v}" for k, v in sorted(out["scenes"].items(), key=lambda kv: -kv[1]))
    letter = out.get("letter") or {}
    text = letter.get("text") or letter.get("body") or ""
    return (f"## 真的玩一整個學期（{date.today().isoformat()}）\n\n"
            f"玩法：{POLICIES[out['policy']].zh}　模擬玩家：{out['level']}　"
            f"共 {out.get('count') or sum(out['scenes'].values())} 場、${out['cost']}、{out['minutes']} 分鐘"
            + (f"　⚠️ {out['stopped']}" if out["stopped"] else "") + "\n\n"
            f"**結局：{out['title']}**（{out['ending']}，學期總分 {out.get('total')}）"
            + (f"　💕 和 {out['romance']} 在一起" if out.get("romance") else "") + "\n\n"
            f"| 項目 | 結果 | |\n| --- | --- | --- |\n{dims}\n\n"
            f"玩了哪些場景：{scenes_n}\n\n每一場的紀錄：`{out['log']}`\n\n"
            + (f"告別信（{letter.get('writer', '')}）：\n\n> " + text.replace("\n", "\n> ") + "\n" if text else ""))


async def main(argv=None):
    ap = argparse.ArgumentParser(description="學期模擬")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("play")
    a1.add_argument("--policy", default="balanced", choices=list(POLICIES))
    a1.add_argument("--level", default="intermediate")
    a1.add_argument("--seed", type=int, default=1)
    a1.add_argument("--budget", type=float, default=5.0)
    a1.add_argument("--days", type=int, default=None)
    a1.add_argument("--preset", default=None)
    a1.add_argument("--resume", action="store_true", help="從上次的存檔點接著跑")
    a1.add_argument("--max-hours", type=float, default=48.0, help="API 不能用時最多等幾小時")
    a2 = sub.add_parser("model")
    a2.add_argument("--runs", type=int, default=300)
    a2.add_argument("--levels", default="all,beginner,intermediate,advanced",
                    help="每個程度各做一張表（all = 所有記錄混在一起）")
    a = ap.parse_args(argv)
    if a.cmd == "play":
        out = await play(a.policy, a.level, a.seed, a.budget, a.preset, a.days, a.resume, a.max_hours)
        print(json.dumps({k: v for k, v in out.items() if k != "letter"}, ensure_ascii=False, indent=1))
        (LOGS / f"{a.policy}_{a.level}.report.md").write_text(report_play(out), encoding="utf-8")
    else:
        parts = []
        for lv in a.levels.split(","):
            paths = logs_for(None if lv == "all" else lv)
            if not paths:
                continue
            table, _ = model(a.runs, paths)
            title = "全部程度的記錄" if lv == "all" else f"模擬玩家程度：{lv}"
            parts.append(f"### {title}（{'、'.join(p.stem for p in paths)}）\n\n{table}\n")
            print(parts[-1], flush=True)
        (LOGS / "model.md").write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
