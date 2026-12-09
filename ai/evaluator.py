"""評分（LLM-as-judge，Claude Sonnet 5.5 結構化輸出）：場景結束時讀整段對話，輸出英文能力的變化。

只負責「判斷」，不能改遊戲狀態；輸出由程式檢查範圍後才寫進玩家檔案。
"""
from pydantic import BaseModel, Field

from . import llm


class Score(BaseModel):
    fluency: int = Field(description="-2 to 2. How smoothly and naturally the player spoke.")
    politeness: int = Field(description="-2 to 2. Polite phrases like please, thank you, excuse me, could I.")
    accuracy: int = Field(description="-2 to 2. Grammar and word choice.")
    vocab: list[str] = Field(description="Up to 5 useful English words or phrases from this scene the player used or should learn.")
    tips: list[str] = Field(description="2 or 3 short tips in Traditional Chinese (繁體中文), each quoting a better English sentence.")
    summary: str = Field(description="One encouraging sentence in Traditional Chinese.")


EVAL_PROMPT = """
You are a strict but kind English speaking coach for a Taiwanese exchange student.
You read the transcript of a role-play and grade ONLY the player's English (lines marked PLAYER).
The other character's lines are context. Lines the player wrote in Chinese count as not speaking
English. Use the full -2..2 range: 0 means average for an intermediate learner.
Write `tips` and `summary` in Traditional Chinese (繁體中文), not English. In each tip, quote the
player's sentence and a more natural English version using 「」 brackets, never double quotes,
e.g. 把「I want milk」改成「Could I get some milk?」比較禮貌。
`vocab` must not be empty: pick useful words from the scene.
"""


def clamp(score: Score) -> dict:
    """引擎端驗證：分數限制在 -2..2，字彙和建議限制數量。"""
    c = lambda v: max(-2, min(2, int(v)))
    return {"fluency": c(score.fluency), "politeness": c(score.politeness), "accuracy": c(score.accuracy),
            "vocab": list(dict.fromkeys(w for v in score.vocab if (w := v.strip(" _-'\"`"))))[:5],
            "tips": [t.strip() for t in score.tips if len(t.strip()) > 3][:3], "summary": score.summary.strip()}


async def evaluate(transcript: list[tuple[str, str]], outcome: dict, scene: str = "Maple Corner Market",
                   focus: str = "everyday spoken English", npc: str = "NPC", usage: llm.Usage | None = None,
                   preset: str | None = None) -> dict | None:
    if not any(who == "PLAYER" for who, _ in transcript):
        return None
    # 只評玩家的英文；NPC 的台詞完整保留當上下文（以前在 CPU 上為了速度只留前 120 字）
    lines = "\n".join(f"{npc.upper()}: {text}" if who == "NPC" else f"{who}: {text}" for who, text in transcript)
    task = (f"<scene>{scene}. Focus of this scene: {focus}.</scene>\n"
            f"<transcript>\n{lines}\n</transcript>\n"
            f"<outcome>{outcome.get('summary_line', '')} "
            f"({outcome['completed']}/{outcome['total_items']} goals).</outcome>")
    resp = await llm.call("eval", system=EVAL_PROMPT.strip(), messages=[{"role": "user", "content": task}],
                          schema=Score, usage=usage, preset=preset)
    return clamp(resp.parsed_output)
