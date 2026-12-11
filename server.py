"""網頁版：python server.py，然後打開 http://localhost:8000

每個瀏覽器分頁一條 WebSocket；玩家檔案（saves/profile.json）所有分頁共用。
流程：標題 → 場景選單（menu）→ 場景（start / say / end）→ 結果 → 回到選單。協定見 docs/protocol.md。
NPC 每說一句話，server 就在背景逐句生成語音，生好一句就通知畫面播放。
"""
import asyncio
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

import scenes
from engine import ending, events
from ai import llm
from ai.group import open_scene
from ai.session import Scene
from ai.stt import MAX_BYTES as STT_MAX_BYTES, STT
from ai.tts import TTS, split_sentences
from engine.profile import Profile

WEB = Path(__file__).with_name("web")
tts = TTS()
stt = STT()
profile = Profile()


def warm_voices():
    """固定台詞先生成（每個場景的開場白、聽不懂中文的回覆），開場不用等。"""
    for s in scenes.all_scenes():
        m = s.skill.meta
        lines = [(m["greeting"], m.get("greeting_emotion", "happy")), (m["language_refusal"], "confused")]
        tts.warm(lines, s.voice or tts.info()["default"], s.voice_speed)


@asynccontextmanager
async def lifespan(app: FastAPI):
    threading.Thread(target=warm_voices, daemon=True).start()
    threading.Thread(target=stt.warm, daemon=True).start()
    yield


app = FastAPI(title="Study Abroad Galgame", lifespan=lifespan)


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/tts/preview")
async def tts_preview(voice: str | None = None):
    """標題畫面的試聽：用超市開場白生成這個聲音，回傳每句的音檔網址。"""
    if not tts.available:
        raise HTTPException(503, "TTS not available")
    meta = scenes.get("supermarket").skill.meta
    urls = []
    for s in split_sentences(meta["greeting"])[:2]:  # 前兩句就夠聽出差別，等待時間少一半
        key, _ = await asyncio.to_thread(tts.synth, s, voice, meta.get("greeting_emotion", "happy"))
        urls.append(f"/tts/{key}.wav")
    return {"urls": urls}


@app.post("/stt")
async def speech_to_text(request: Request, prompt: str = ""):
    """按住麥克風錄的一段話（webm/opus 原始位元組）→ 本機 Whisper 轉成文字。"""
    if not stt.available:
        raise HTTPException(503, "STT not available")
    audio = await request.body()
    if not audio:
        raise HTTPException(400, "empty audio")
    if len(audio) > STT_MAX_BYTES:
        raise HTTPException(413, "audio too long")
    try:
        return await asyncio.to_thread(stt.transcribe, audio, prompt[:300])
    except Exception as e:   # 壞掉的音檔、格式不支援
        raise HTTPException(400, f"cannot decode audio: {type(e).__name__}")


@app.get("/tts/{key}.wav")
def tts_audio(key: str):
    data = tts.get(key)
    if data is None:
        raise HTTPException(404, "not generated")
    return Response(data, media_type="audio/wav", headers={"Cache-Control": "max-age=86400"})


def menu() -> dict:
    cards = [s.card(profile) for s in scenes.all_scenes() if s.visible(profile)]
    cards.sort(key=lambda c: not c["emergency"])  # 突發事件排最前面
    return {"type": "menu", "profile": profile.view(), "scenes": cards}


class Connection:
    """一條 WebSocket 的狀態：送訊息要排隊（語音任務和對話會同時送），語音一次只做最新的一句。"""

    def __init__(self, ws: WebSocket):
        self.ws = ws
        self.lock = asyncio.Lock()
        self.voice_on = False
        self.voice = None          # 玩家選的 Maya 聲音
        self.npc_voice = None      # 目前場景 NPC 的聲音（None = 用玩家選的）
        self.npc_speed = 1.0
        self.line_id = 0
        self.voice_task: asyncio.Task | None = None
        self.warm_task: asyncio.Task | None = None   # 場景開始時的 prompt cache 預熱

    async def send(self, ev: dict):
        async with self.lock:
            await self.ws.send_json(ev)

    async def emit(self, ev: dict):
        if ev.get("type") == "clerk":
            self.line_id += 1
            ev = {**ev, "id": self.line_id}
            await self.send(ev)
            self.speak(ev)
        else:
            await self.send(ev)

    def speak(self, ev: dict):
        if self.voice_task and not self.voice_task.done():
            self.voice_task.cancel()  # 玩家已經往下講了，舊台詞的語音不用做完
        if self.voice_on and tts.available:
            self.voice_task = asyncio.create_task(self._voice(ev))

    async def _voice(self, ev: dict):
        sentences = split_sentences(ev["line"])
        voice = ev.get("voice") or self.npc_voice or self.voice   # 多人場景：每句台詞帶自己的聲音
        for i, s in enumerate(sentences):
            last = i == len(sentences) - 1
            try:
                key, _ = await asyncio.to_thread(tts.synth, s, voice, ev.get("emotion", "neutral"), self.npc_speed)
            except asyncio.CancelledError:
                raise
            except Exception as e:  # 生成失敗 → 畫面改用瀏覽器語音念這句
                await self.send({"type": "voice", "id": ev["id"], "seq": i, "error": str(e)[:200], "text": s, "last": last})
                continue
            await self.send({"type": "voice", "id": ev["id"], "seq": i, "url": f"/tts/{key}.wav", "last": last})


@app.websocket("/ws")
async def play(ws: WebSocket):
    await ws.accept()
    conn = Connection(ws)
    await conn.send({**llm.info(), "tts": tts.info(), "stt": stt.info()})
    scene: Scene | None = None
    try:
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            try:
                if kind == "voice":  # 畫面上開關語音、換聲音
                    conn.voice_on = bool(msg.get("on"))
                    conn.voice = msg.get("voice") or conn.voice
                elif kind == "menu":
                    scene = None
                    await conn.send(menu())
                elif kind == "end_day":
                    profile.end_day()
                    end = profile.data.get("ending")
                    if end and end.get("letter") is None and end.get("writer"):  # 學期結束：最親近的人寫一封信
                        await conn.send({"type": "evaluating", "what": "letter"})
                        profile.set_letter(await ending.write_letter(profile.data, end, preset=msg.get("provider")))
                    await conn.send(menu())
                elif kind == "debug_event":  # 測試用：直接觸發突發事件（也可以用 python -m engine.events）
                    profile.trigger_event(msg.get("kind") if msg.get("kind") in events.KINDS else "clinic")
                    await conn.send(menu())
                elif kind == "new_game":
                    profile.reset()
                    await conn.send(menu())
                elif kind == "start":
                    defn = scenes.get(msg.get("scene") or "supermarket")
                    ok, reason = defn.available(profile)
                    if not ok:
                        await conn.send({"type": "error", "message": reason})
                        continue
                    conn.voice_on = bool(msg.get("voice_on", conn.voice_on))
                    conn.voice = msg.get("voice") or conn.voice
                    scene = open_scene(msg.get("provider"), defn.id, profile)
                    conn.warm_task = asyncio.create_task(scene.prewarm())   # 背景預熱 prompt cache，不等它
                    defn = scene.defn   # 依玩家檔案決定的這一場（約會對象）
                    conn.npc_voice, conn.npc_speed = defn.voice, defn.voice_speed
                    await conn.send(defn.intro())
                    await conn.send(scene.state())
                    await conn.emit(scene.greeting())
                elif scene is None:
                    await conn.send({"type": "error", "message": "請先從選單選一個場景"})
                elif kind == "say" and (text := str(msg.get("text", "")).strip()[:500]):
                    if scene.ctx.finished:
                        await conn.send({"type": "scene_over"})
                        continue
                    async for ev in scene.turn(text):
                        await conn.emit(ev)
                elif kind == "end":
                    await conn.send({"type": "evaluating"})
                    result = await scene.finish()
                    scene = None  # 一場只結算一次
                    await conn.send(result)
            except WebSocketDisconnect:
                raise
            except Exception as e:  # 網路斷線、額度用完時不讓整場遊戲當掉
                await conn.send({"type": "error", "message": f"{type(e).__name__}: {str(e)[:300]}"})
    except WebSocketDisconnect:
        pass
    finally:
        if conn.voice_task:
            conn.voice_task.cancel()


app.mount("/", StaticFiles(directory=WEB), name="web")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
