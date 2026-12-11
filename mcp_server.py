"""MCP server：把遊戲的場景和場景工具開放給 MCP 客戶端（Claude Code、Claude Desktop……）。

兩種用法：
1. 當玩家：list_scenes → start_scene → say（NPC 由遊戲自己的 Claude 扮演）→ end_scene 拿到評分
2. 當 NPC 的大腦：scene_tools 列出場景的工具，use_scene_tool 直接呼叫（查價、加購物籃、開藥……），
   和遊戲裡的 NPC 走同一套參數驗證、上鎖、工具次數上限和安全檢查（開會過敏的藥一樣會被擋）
資源：game://scenes/{id}/skill（場景的 SKILL.md）、game://scenes/{id}/handout（講義或情境卡）

安全：MCP 開的場景一律不讀寫玩家存檔（saves/），是沙盒；一個 MCP 連線最多同時開 8 場。
stdout 是協定用的：mcp 2.x 在服務期間會把 fd 1 導到 stderr，所以遊戲程式裡的 print 不會弄壞協定。

執行：
  python mcp_server.py                 # stdio（給 Claude Code / Claude Desktop）
  claude mcp add galgame -- python C:/path/to/english_galgame/mcp_server.py
"""
import itertools
import json

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import replay
import scenes
from ai.group import open_scene

MAX_SESSIONS = 8

server = MCPServer(
    name="english-galgame",
    instructions=("An English-learning study-abroad game. Use list_scenes, then start_scene, then say to talk "
                  "to the characters in English, and end_scene to get the score. To act as a character "
                  "yourself, use scene_tools and use_scene_tool. Sessions are sandboxed: no save files change."))

_sessions: dict[str, object] = {}
_ids = itertools.count(1)


def _session(session_id: str):
    s = _sessions.get(session_id)
    if s is None:
        raise ToolError(f"No session {session_id!r}. Call start_scene first.")
    return s


def _screen(scene) -> dict:
    """玩家在畫面上看得到的東西（目標、清單、講義 / 情境卡），不含 NPC 的內部狀態。"""
    snap = scene.defn.snapshot(scene.ctx)
    return {k: snap.get(k) for k in ("objectives", "panel", "handout", "finished") if snap.get(k) is not None}


@server.tool()
def list_scenes() -> list[dict]:
    """List every scene in the game: id, title, the character you talk to, and the goal."""
    out = []
    for d in scenes.all_scenes():
        intro = d.intro()
        out.append({"id": d.id, "title": d.title, "npc": d.npc, "goal": intro.get("goal", ""),
                    "emergency": d.emergency, "has_tools": bool(scene_tools(d.id))})
    return out


def _tools(defn) -> list:
    try:
        return defn.tools()
    except NotImplementedError:
        return []


@server.tool()
def start_scene(scene_id: str, preset: str = "balanced") -> dict:
    """Start a sandboxed scene. Returns a session_id, the scene goal, the character's greeting and the screen.

    Args:
        scene_id: A scene id from list_scenes, e.g. "supermarket" or "clinic".
        preset: Model preset for the characters: "balanced" (faster) or "quality".
    """
    if scene_id not in {d.id for d in scenes.all_scenes()}:
        raise ToolError(f"Unknown scene {scene_id!r}. Use list_scenes.")
    if len(_sessions) >= MAX_SESSIONS:
        raise ToolError(f"Too many open sessions ({MAX_SESSIONS}). End one with end_scene first.")
    scene = open_scene(preset, scene_id, replay.replay_profile(scene_id))   # 示範存檔（暫存檔，不是 saves/）
    replay.fix_context(scene, f"{scene_id}_mcp")
    sid = f"{scene_id}-{next(_ids)}"
    _sessions[sid] = scene
    g = scene.greeting()
    return {"session_id": sid, "title": scene.defn.title, "goal": scene.defn.intro().get("goal", ""),
            "you_are": scene.defn.player_role, "greeting": {"speaker": g.get("speaker") or scene.defn.npc,
                                                             "line": g["line"]},
            "screen": _screen(scene)}


@server.tool()
async def say(session_id: str, text: str) -> dict:
    """Say one line in English to the character(s) in a scene. Returns their replies, the tools they used,
    any guardrail events, and the updated screen.

    Args:
        session_id: From start_scene.
        text: What you say, in English (1 to 3 sentences).
    """
    scene = _session(session_id)
    if scene.ctx.finished:
        return {"replies": [], "finished": True, "note": "The scene is over. Call end_scene."}
    replies, tools, guards = [], [], []
    async for ev in scene.turn(text[:500]):
        if ev["type"] == "clerk":
            replies.append({"speaker": ev.get("speaker") or scene.defn.npc, "line": ev["line"],
                            "emotion": ev["emotion"]})
        elif ev["type"] == "tool":
            tools.append({"name": ev["name"], "args": ev["args"], "result": ev["result"]})
        elif ev["type"] == "guardrail":
            guards.append({"name": ev["name"], "detail": ev["detail"]})
    return {"replies": replies, "npc_tools": tools, "guardrails": guards, "finished": scene.ctx.finished,
            "screen": _screen(scene)}


@server.tool()
async def end_scene(session_id: str) -> dict:
    """End a scene and get the result: goals completed, the English score, tips and new words."""
    scene = _sessions.pop(session_id, None)
    if scene is None:
        raise ToolError(f"No session {session_id!r}.")
    r = await scene.finish()
    return {k: r.get(k) for k in ("title", "summary_line", "completed", "total_items", "items", "score",
                                  "notes", "usage")}


@server.tool()
def scene_tools(scene_id: str) -> list[dict]:
    """List the tools a scene's character can use (name, description, JSON input schema).
    Multi-character scenes and tool-less scenes return an empty list."""
    d = scenes.get(scene_id)
    return [] if getattr(d, "cast", None) else [t.spec() for t in _tools(d)]


@server.tool()
def use_scene_tool(session_id: str, name: str, arguments: dict | None = None) -> dict:
    """Use one of the scene's character tools yourself (act as the character). Arguments are validated and
    the game's rules still apply. Returns the tool result and the updated screen.

    Args:
        session_id: From start_scene.
        name: A tool name from scene_tools.
        arguments: The tool's arguments as a JSON object.
    """
    scene = _session(session_id)
    if name not in (getattr(scene, "tools", None) or {}):
        raise ToolError(f"This scene has no tool {name!r}. Use scene_tools.")
    result, error = scene._run(name, arguments or {})   # 和 NPC 呼叫工具走同一條路
    return {"result": result, "is_error": error, "screen": _screen(scene)}


@server.resource("game://scenes/{scene_id}/skill", mime_type="text/markdown")
def scene_skill(scene_id: str) -> str:
    """The scene's SKILL.md body: the character's persona and rules."""
    return scenes.get(scene_id).skill.body


@server.resource("game://scenes/{scene_id}/handout", mime_type="application/json")
def scene_handout(scene_id: str) -> str:
    """What the player sees beside the dialogue: handout, case card or phrase list (may be null)."""
    scene = open_scene(None, scene_id, replay.replay_profile(scene_id))   # 約會需要先有關係：用示範存檔
    replay.fix_context(scene, scene_id)
    return json.dumps(scene.defn.snapshot(scene.ctx).get("handout"), ensure_ascii=False)


if __name__ == "__main__":
    server.run("stdio")
