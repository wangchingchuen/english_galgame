"""Scene.turn 的保護機制，用假的模型測（不需要 Ollama）。"""
import asyncio

from agents.items import ModelResponse
from agents.models.interface import Model
from agents.usage import Usage
from openai.types.responses import (Response, ResponseCompletedEvent, ResponseFunctionToolCall,
                                    ResponseOutputMessage, ResponseOutputText)

from ai.npc import parse_reply
from ai.session import Scene
from scenes.base import TOOL_BUDGET


def _text(s):
    return ResponseOutputMessage(id="m", type="message", role="assistant", status="completed",
                                 content=[ResponseOutputText(type="output_text", text=s, annotations=[])])


class LoopingModel(Model):
    """模仿實測的 qwen2.5：每一步都平行呼叫同一堆工具，永遠不回話。沒有工具可用時才回話。"""
    def __init__(self):
        self.calls = 0

    def _output(self, tools):
        if not tools:
            return [_text("[thinking] When did it start?")]
        self.calls += 1
        return [ResponseFunctionToolCall(id=f"f{self.calls}{i}", call_id=f"c{self.calls}{i}", type="function_call",
                                         name="prescribe", arguments='{"medicine": "ibuprofen"}') for i in range(4)]

    async def get_response(self, system_instructions, input, model_settings, tools, *a, **k):
        return ModelResponse(output=self._output(tools), usage=Usage(), response_id=None)

    async def stream_response(self, system_instructions, input, model_settings, tools, *a, **k):
        resp = Response.model_construct(id="r", output=self._output(tools), usage=None, created_at=0,
                                        model="fake", object="response", parallel_tool_calls=True, tool_choice="auto",
                                        tools=[])
        yield ResponseCompletedEvent.model_construct(type="response.completed", response=resp, sequence_number=0)


def test_tool_loop_is_cut_and_history_stays_clean():
    s = Scene("ollama", "clinic")
    fake = LoopingModel()
    s.agent = s.agent.clone(model=fake)
    s.talker = s.talker.clone(model=fake)

    async def go():
        return [ev async for ev in s.turn("I have a fever and a headache.")]

    events = asyncio.run(go())
    assert TOOL_BUDGET < len(s.ctx.tool_log) <= TOOL_BUDGET + 4 and fake.calls <= 4   # 不會叫到 300 次
    assert any(e.get("name") == "tool_budget" for e in events)
    assert [e["line"] for e in events if e["type"] == "clerk"] == ["When did it start?"]
    assert len(s.history) == 3 and "function_call" not in str(s.history)          # 開場白、玩家、NPC


def test_parse_reply_drops_tool_name_line():
    assert parse_reply("prescribe\n[thinking] Take two tablets.").line == "Take two tablets."
    r = parse_reply("record_history record_symptoms\n[thinking] Thanks. When did it start?")
    assert r.line == "Thanks. When did it start?" and r.emotion == "thinking"
    assert parse_reply("[happy] Sure! [thinking] hmm").line == "Sure! [thinking] hmm"
