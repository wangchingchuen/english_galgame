"""長期記憶：場景結束時，記憶 Agent 從「玩家說過的話」抽出玩家自己的事，程式驗證後才存進玩家檔案。

- 記憶 Agent 只看玩家的句子（不看 NPC 的），每件事一行，用「The student ...」開頭
- 程式驗證（validate）：每個內容字（去掉 is、likes、from 這類功能字）都要真的出現在玩家說的話裡；
  提到其他角色、問句、太長、重複的都不要。模型自己編的事（玩家沒說過）會被擋掉
- 存在 profile["memories"][角色]，下一次約會放進那個角色的 <current_state>，他會主動提起
"""
import os
import re

from agents import Agent, ModelSettings, Runner

MAX_NEW = 3        # 一場最多記幾件事
MAX_WORDS = 16

MEMORY_PROMPT = """You read the lines a student said in a conversation. Sentences with "I", "my" and "me"
are about the student. List the facts the student told about THEMSELVES: where they are from, what they
did, what they like, their family and friends, their plans, their feelings.
- One fact per line. Every line starts with "- The student".
- Use the student's own words. Never guess and never add facts the student did not say.
- Never list facts about other people, and never turn a question into a fact.
- At most 3 lines. Write "- none" only if the student said nothing about themselves.

Example:
Student said: "Do you like music? I play the guitar. My brother lives in Tainan."
- The student plays the guitar.
- The student's brother lives in Tainan.
"""

STOP = set("""the student they them their is are was were be been am a an and or but to of in on at for from with
by as it its it's this that these those there here very really so too also just much many lot lots some any
likes like liked loves love loved enjoys enjoy enjoyed wants want wanted has have had does do did doesn't don't
not no studies study studying lives live lived comes come came grew grow up plans plan planning going go goes
will would can could should might feels feel felt thinks think thought says said say who what when where which
how about one ones thing things time times every each favorite favourite usually often sometimes always never
being get gets got make makes made because when while into out more most other year years old new""".split())
OTHERS = re.compile(r"\b(sofia|kofi|hana|jordan|professor|none)\b", re.I)
WORD = re.compile(r"[a-z][a-z'\-]*")


def content_words(text: str) -> list[str]:
    return [w for w in WORD.findall(text.lower()) if len(w) >= 3 and w not in STOP]


def _seen(word: str, said: set[str]) -> bool:
    """玩家真的說過這個字：完全一樣，或是同一個字的變化（swimming / swim、cats / cat）。"""
    for s in said:
        if s == word or s.rstrip("s") == word.rstrip("s"):
            return True
        common = len(os.path.commonprefix([s, word]))
        if common >= 4 and common >= min(len(s), len(word)) - 3:
            return True
    return False


def validate(fact: str, said_text: str, existing: list[str] | None = None) -> str | None:
    """一行模型輸出 → 驗證過的記憶（「The student is from Taichung.」）；不合格回傳 None。"""
    f = re.sub(r"^\s*[-*•\d.)]+\s*", "", fact or "").strip().strip('"').strip()
    if not re.match(r"(?i)the student\b", f) or "?" in f or OTHERS.search(f):
        return None
    if len(f.split()) > MAX_WORDS:
        return None
    words = content_words(f[len("the student"):])
    said = set(WORD.findall(said_text.lower()))
    if not words or not all(_seen(w, said) for w in words):
        return None
    f = "The student" + f[len("the student"):].rstrip(" .!") + "."
    key = set(words)
    for old in existing or []:
        if set(content_words(old[len("the student"):])) >= key:  # 已經記得一樣（或更完整）的事
            return None
    return f


def pick(raw: str, said_text: str, existing: list[str] | None = None) -> list[str]:
    out: list[str] = []
    for line in (raw or "").splitlines():
        f = validate(line, said_text, list(existing or []) + out)
        if f:
            out.append(f)
        if len(out) >= MAX_NEW:
            break
    return out


async def extract(model, player_lines: list[str], existing: list[str] | None = None) -> list[str]:
    said = "\n".join(t for t in player_lines if t.strip())
    if len(content_words(said)) < 2:
        return []
    agent = Agent(name="Memory", instructions=MEMORY_PROMPT, model=model,
                  model_settings=ModelSettings(temperature=0))
    result = await Runner.run(agent, f"<student_said>\n{said}\n</student_said>", max_turns=1)
    return pick(str(result.final_output), said, existing)
