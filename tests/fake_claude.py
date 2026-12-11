"""測試用的假 Claude client：和 anthropic.AsyncAnthropic 一樣的 messages.create / parse 介面，不連網路。

handler(kw) 收到送給 API 的參數，回傳：
- 字串                       → 一段文字回答（stop_reason = end_turn）
- [("tool", 名稱, 參數), …]  → 工具呼叫（stop_reason = tool_use）
- dict（請求有 output_format）→ 結構化輸出（parsed_output）
- Exception                  → 丟出這個錯誤
"""
import inspect
import itertools
import json
import re
from types import SimpleNamespace

_ids = itertools.count(1)


def text_block(s: str):
    return SimpleNamespace(type="text", text=s)


def tool_block(name: str, args: dict):
    return SimpleNamespace(type="tool_use", id=f"toolu_{next(_ids)}", name=name, input=args)


def who(kw: dict) -> str:
    """這個請求是誰：director / memory / eval / exam / letter，或 NPC 的名字。"""
    system = kw["system"] if isinstance(kw["system"], str) else " ".join(b["text"] for b in kw["system"])
    if "role-playing a Taiwanese exchange student" in system:
        return "player"
    if system.startswith("You are the director"):
        return "director"
    if "List the facts the student told" in system:
        return "memory"
    if "speaking coach" in system:
        return "eval"
    if "independent grader" in system:
        return "exam"
    if m := re.search(r"Only speak as ([^.]+)\.", system):
        return m.group(1)
    return "letter"


def last_text(kw: dict) -> str:
    """最後一則 user 訊息的文字（system message 之前那一則）。"""
    for m in reversed(kw["messages"]):
        if m["role"] == "user" and isinstance(m["content"], str):
            return m["content"]
    return ""


class _Api:
    """參數先用真的 SDK 方法的簽名檢查：SDK 不接受的參數（例如非 beta 的 parse 沒有 cache_control）這裡也會報錯。"""

    def __init__(self, owner, real):
        self.owner, self.real = owner, real

    def _check(self, name, kw):
        inspect.signature(getattr(self.real, name)).bind(None, **kw)

    async def create(self, **kw):
        self._check("create", kw)
        return self.owner._run(kw, None)

    async def parse(self, output_format=None, **kw):
        self._check("parse", {**kw, "output_format": output_format})
        return self.owner._run(kw, output_format)


class FakeClaude:
    def __init__(self, handler=None):
        from anthropic.resources.beta.messages import AsyncMessages as BetaMessages
        from anthropic.resources.messages import AsyncMessages
        self.handler = handler or self._unexpected
        self.calls: list[dict] = []
        self.messages = _Api(self, AsyncMessages)
        self.beta = SimpleNamespace(messages=_Api(self, BetaMessages))

    @staticmethod
    def _unexpected(kw):
        raise AssertionError(f"測試不應該呼叫 Claude（{who(kw)}）")

    def roles(self) -> list[str]:
        return [who(kw) for kw in self.calls]

    def _run(self, kw: dict, schema):
        self.calls.append({**kw, "messages": list(kw["messages"])})
        if kw.get("max_tokens") == 0:   # 預熱：只做 prefill，沒有輸出
            return SimpleNamespace(model=kw["model"], content=[], stop_reason="max_tokens", parsed_output=None,
                                   usage=SimpleNamespace(input_tokens=0, output_tokens=0, cache_read_input_tokens=0,
                                                         cache_creation_input_tokens=100))
        out = self.handler(kw)
        if isinstance(out, Exception):
            raise out
        usage = SimpleNamespace(input_tokens=10, output_tokens=5, cache_read_input_tokens=0,
                                cache_creation_input_tokens=0)
        msg = SimpleNamespace(model=kw["model"], usage=usage, stop_reason="end_turn", parsed_output=None)
        if schema is not None:
            msg.parsed_output = schema.model_validate(out)
            msg.content = [text_block(json.dumps(out))]
        elif isinstance(out, list):
            msg.content = [tool_block(name, args) for _, name, args in out]
            msg.stop_reason = "tool_use"
        else:
            msg.content = [text_block(out)]
        return msg
