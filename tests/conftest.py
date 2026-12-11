"""所有測試都換成假的 Claude client：不連網路、不花錢；哪個測試意外呼叫模型會直接失敗。"""
import pytest

from ai import llm
from fake_claude import FakeClaude


@pytest.fixture(autouse=True)
def claude():
    fake = FakeClaude()
    llm.set_client(fake)
    yield fake
    llm.set_client(None)
