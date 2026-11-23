"""每場遊戲的狀態都繼承 SceneContext：guardrail 需要知道這一輪呼叫了哪些工具。"""
import threading
from dataclasses import dataclass, field


@dataclass
class SceneContext:
    tool_log: list = field(default_factory=list)
    turn_start: int = 0  # 這一輪開始時 tool_log 的長度
    player_text: str = ""  # 玩家這一輪說的話：工具可以用來檢查 NPC 記下的事是不是玩家真的講過
    # 模型一次呼叫多個工具時，SDK 會平行執行；同一場遊戲的工具一次只讓一個跑
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def finished(self) -> bool:
        return False
