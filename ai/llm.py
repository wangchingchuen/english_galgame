"""Claude API：遊戲裡所有的模型呼叫都走這裡，依功能分配不同的模型。

| 功能      | 預設（balanced）          | 為什麼                                       |
|-----------|---------------------------|----------------------------------------------|
| npc       | Haiku 5.5，effort low     | 每句話都要呼叫，要快；Claude 工具呼叫很穩    |
| director  | Haiku 5.5，effort low     | 多人場景決定誰說話，只回一個名字             |
| memory    | Haiku 5.5，effort low     | 抽出玩家說過的事，程式還會再驗證             |
| eval      | Sonnet 5.5，effort medium | 場景結束評分一次，要準                       |
| exam      | Opus 5.5，effort medium   | 期中、期末考，影響成績                       |
| letter    | Opus 5.5，effort medium   | 學期結束的告別信，一學期一封                 |
| player    | Sonnet 5.5，effort low    | 模擬玩家（ai/simulator.py，測試用）：要演得像真的學習者 |

另一組 quality：NPC 和記憶也用 Sonnet 5.5、評分用 Opus 5.5（比較貴、慢一點）。
每個功能都可以用環境變數覆寫：MODEL_NPC=claude-sonnet-5-5、EFFORT_EVAL=high……

效能：
- Prompt caching：system（場景規則）和工具定義固定不變放在最前面，每輪的遊戲狀態改用
  mid-conversation system message 接在對話後面，所以整段歷史都能從快取讀（輸入 1 折價、首字延遲變短）
- 結構化輸出（output_format）：評分、考試、記憶、導演直接拿到驗證過的 JSON，不用再解析、重試
- Opus / Sonnet 開啟伺服器端 fallback：萬一被安全分類器誤擋，同一個請求自動換模型重跑
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

import anthropic
from pydantic import BaseModel

try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except ImportError:
    pass

HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"

# 美元 / 每 100 萬 token（輸入, 輸出）。快取讀取 0.1 倍、寫入 1.25 倍
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.00, 10.00), OPUS: (4.00, 20.00)}
FALLBACK_BETA = "server-side-fallback-2026-07-01"
FALLBACK_MODELS = {SONNET, OPUS}


@dataclass(frozen=True)
class Role:
    model: str
    effort: str
    max_tokens: int


PRESETS: dict[str, dict[str, Role]] = {
    "balanced": {
        "npc": Role(HAIKU, "low", 2048),
        "director": Role(HAIKU, "low", 1024),
        "memory": Role(HAIKU, "low", 2048),
        "eval": Role(SONNET, "medium", 8000),
        "exam": Role(OPUS, "medium", 12000),
        "letter": Role(OPUS, "medium", 6000),
        "player": Role(SONNET, "low", 4096),
    },
    "quality": {
        "npc": Role(SONNET, "low", 4096),
        "director": Role(HAIKU, "low", 1024),
        "memory": Role(SONNET, "low", 4096),
        "eval": Role(OPUS, "medium", 8000),
        "exam": Role(OPUS, "high", 16000),
        "letter": Role(OPUS, "medium", 6000),
        "player": Role(SONNET, "low", 4096),
    },
}
LABELS = {"balanced": "Claude 均衡（NPC Haiku 5.5 · 評分 Sonnet 5.5 · 考試 Opus 5.5）",
          "quality": "Claude 高品質（NPC Sonnet 5.5 · 評分 Opus 5.5）"}


def default_preset() -> str:
    p = os.getenv("CLAUDE_PRESET", "balanced")
    return p if p in PRESETS else "balanced"


def role(name: str, preset: str | None = None) -> Role:
    r = PRESETS.get(preset or "", PRESETS[default_preset()])[name]
    return Role(os.getenv(f"MODEL_{name.upper()}", r.model), os.getenv(f"EFFORT_{name.upper()}", r.effort),
                r.max_tokens)


def available() -> bool:
    """有沒有 Claude 的憑證：API key，或 `ant auth login` 留下的登入檔。"""
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return True
    cfg = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config") / "anthropic"
    return cfg.exists() and any(cfg.rglob("*"))


def info() -> dict:
    ok = available()
    return {"type": "info", "default": default_preset(),
            "providers": [{"id": p, "label": LABELS[p] + ("" if ok else "（沒有 API key）"), "available": ok}
                          for p in PRESETS]}


# ---------- 用量 ----------
@dataclass
class Usage:
    input: int = 0          # 沒有快取的輸入
    output: int = 0
    cache_read: int = 0
    cache_write: int = 0
    cost: float = 0.0       # 美元（估算）
    calls: int = 0
    by_model: dict = field(default_factory=dict)

    @property
    def tokens(self) -> int:
        return self.input + self.output + self.cache_read + self.cache_write

    def add(self, model: str, u) -> int:
        i, o = getattr(u, "input_tokens", 0) or 0, getattr(u, "output_tokens", 0) or 0
        cr = getattr(u, "cache_read_input_tokens", 0) or 0
        cw = getattr(u, "cache_creation_input_tokens", 0) or 0
        pin, pout = PRICES.get(model, PRICES[OPUS])
        cost = (i * pin + cr * pin * 0.1 + cw * pin * 1.25 + o * pout) / 1_000_000
        self.input, self.output, self.cache_read, self.cache_write = (
            self.input + i, self.output + o, self.cache_read + cr, self.cache_write + cw)
        self.cost += cost
        self.calls += 1
        self.by_model[model] = self.by_model.get(model, 0) + i + o + cr + cw
        return i + o + cr + cw

    def view(self) -> dict:
        prompt = self.input + self.cache_read + self.cache_write
        return {"tokens": self.tokens, "cost": round(self.cost, 5), "calls": self.calls,
                "cache_hit": round(self.cache_read / prompt, 2) if prompt else 0.0}


class Refused(RuntimeError):
    """模型（和 fallback）拒絕回答。"""


# ---------- 額度用完、過載、斷線：長時間的批次（學期模擬）會暫停，等恢復再繼續 ----------
OUTAGE_WORDS = ("credit balance", "billing", "quota", "overloaded", "rate limit", "rate_limit")
outages = 0                 # 這個行程碰到過幾次「暫時不能用」的錯誤（很多地方會吞掉錯誤，用計數器才看得到）
last_outage = ""


def is_outage(e: BaseException) -> bool:
    """額度不足 / 速率限制 / 過載 / 伺服器錯誤 / 連不上：等一下就會好，不是程式的錯。"""
    if isinstance(e, (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError)):
        return True
    status = getattr(e, "status_code", None)
    if status in (402, 429, 529) or (isinstance(status, int) and status >= 500):
        return True
    msg = str(e).lower()
    return isinstance(e, anthropic.APIError) and any(w in msg for w in OUTAGE_WORDS)


def _note_outage(e: BaseException) -> None:
    global outages, last_outage
    if is_outage(e):
        outages += 1
        last_outage = f"{type(e).__name__}: {str(e)[:160]}"


async def probe() -> bool:
    """最便宜的一次呼叫（Haiku、1 個 token）：額度恢復了沒。"""
    try:
        await client().messages.create(model=role("npc").model, max_tokens=1,
                                       messages=[{"role": "user", "content": "hi"}])
        return True
    except Exception as e:
        _note_outage(e)
        return False


_client: anthropic.AsyncAnthropic | None = None


def client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(max_retries=3, timeout=60.0)  # 429 / 529 由 SDK 自動退避重試
    return _client


def set_client(c) -> None:
    """測試用：換成假的 client。"""
    global _client
    _client = c


def system_blocks(system: str | list) -> list:
    """system prompt 最後一段放一個明確的快取斷點：工具 + 場景規則這段固定前綴一定讀得到，
    不受後面對話怎麼變影響（再加上頂層的自動斷點跟著對話往後移）。"""
    if isinstance(system, list):
        return system
    return [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]


async def call(name: str, *, system: str | list, messages: list, tools: list | None = None,
               schema: type[BaseModel] | None = None, usage: Usage | None = None, preset: str | None = None):
    """呼叫一次 Claude。回傳 SDK 的 Message（有 schema 時多一個 .parsed_output）。

    - 快取：system 結尾一個明確斷點 + 頂層 cache_control 自動斷點（放在最後一個區塊，下一次請求接著讀）
    - Sonnet / Opus：伺服器端 fallback（"default" 依拒絕類別自動選備援模型）
    """
    r = role(name, preset)
    kw = dict(model=r.model, max_tokens=r.max_tokens, system=system_blocks(system), messages=messages,
              cache_control={"type": "ephemeral"}, output_config={"effort": r.effort})
    if tools:
        kw["tools"] = tools
    # 結構化輸出一律走 beta 端點：非 beta 的 messages.parse() 不接受頂層 cache_control（實測 TypeError）
    api = client().beta.messages if (schema or r.model in FALLBACK_MODELS) else client().messages
    if r.model in FALLBACK_MODELS:
        kw.update(betas=[FALLBACK_BETA], fallbacks="default")
    try:
        resp = await (api.parse(output_format=schema, **kw) if schema else api.create(**kw))
    except Exception as e:
        _note_outage(e)
        raise
    if usage is not None:
        usage.add(getattr(resp, "model", r.model) or r.model, resp.usage)
    if resp.stop_reason == "refusal":
        raise Refused(f"{r.model} 拒絕回答")
    return resp


async def prewarm(name: str, *, system: str | list, tools: list | None = None, usage: Usage | None = None,
                  preset: str | None = None) -> None:
    """預熱：max_tokens=0 的請求只做 prefill，把「工具 + system」寫進快取，不產生任何輸出。
    場景一開始（NPC 打招呼、玩家還在讀的時候）送出，玩家第一句話就不用等冷啟動。失敗不影響遊戲。"""
    r = role(name, preset)
    kw = dict(model=r.model, max_tokens=0, system=system_blocks(system), output_config={"effort": r.effort},
              messages=[{"role": "user", "content": "(warm-up)"}])
    if tools:
        kw["tools"] = tools
    try:
        resp = await client().messages.create(**kw)
        if usage is not None:
            usage.add(r.model, resp.usage)
    except Exception as e:
        print(f"[prewarm] {type(e).__name__}: {e}")


def text_of(resp) -> str:
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
