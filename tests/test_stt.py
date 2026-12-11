"""本機語音辨識（ai/stt.py）和 POST /stt。真的模型有下載才跑辨識測試。"""
import io
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

import server
from ai import stt as stt_mod
from ai.stt import STT


class FakeSTT:
    available = True

    def __init__(self):
        self.calls = []

    def info(self):
        return {"available": True, "engine": "Whisper fake"}

    def warm(self):
        pass

    def transcribe(self, audio, prompt=""):
        self.calls.append((audio, prompt))
        if audio == b"broken":
            raise ValueError("bad")
        return {"text": "Where is the milk?", "seconds": 1.2, "took": 0.1}


@pytest.fixture
def client(monkeypatch):
    fake = FakeSTT()
    monkeypatch.setattr(server, "stt", fake)
    monkeypatch.setattr(server.tts, "warm", lambda *a, **k: None)
    with TestClient(server.app) as c:
        yield c, fake


def test_missing_model_is_not_available(tmp_path):
    s = STT(model_dir=tmp_path, name="base.en")
    assert not s.available and s.info() == {"available": False, "engine": "browser"}


def test_endpoint_transcribes_with_npc_line_as_prompt(client):
    c, fake = client
    r = c.post("/stt?prompt=Milk%20is%20in%20aisle%203.", content=b"\x1aE\xdf\xa3webm",
               headers={"Content-Type": "audio/webm"})
    assert r.status_code == 200 and r.json()["text"] == "Where is the milk?"
    assert fake.calls == [(b"\x1aE\xdf\xa3webm", "Milk is in aisle 3.")]


def test_endpoint_rejects_bad_input(client, monkeypatch):
    c, fake = client
    assert c.post("/stt", content=b"").status_code == 400
    assert c.post("/stt", content=b"broken").status_code == 400
    monkeypatch.setattr(server, "STT_MAX_BYTES", 10)
    assert c.post("/stt", content=b"x" * 11).status_code == 413
    fake.available = False
    assert c.post("/stt", content=b"abc").status_code == 503


def test_info_message_tells_the_browser(client):
    c, _ = client
    with c.websocket_connect("/ws") as ws:
        info = ws.receive_json()
    assert info["stt"] == {"available": True, "engine": "Whisper fake"}


@pytest.mark.skipif(not STT().available, reason="Whisper 模型沒有下載（python -m ai.stt --download）")
def test_real_whisper_on_a_tone_and_on_tts():
    s = STT()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:   # 一秒的靜音：不能幻聽出句子
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(np.zeros(16000, dtype=np.int16).tobytes())
    out = s.transcribe(buf.getvalue())
    assert out["text"] == "" and out["seconds"] == 1.0
    from ai.tts import TTS
    tts = TTS()
    if not tts.available:
        pytest.skip("Kokoro 沒有下載")
    _, data = tts.synth("Could I get a dozen eggs, please?", voice="am_michael")
    assert "dozen eggs" in s.transcribe(data)["text"].lower()
    assert "dozen eggs" in s.transcribe(to_webm(data))["text"].lower()   # 瀏覽器 MediaRecorder 送的格式


def to_webm(wav: bytes) -> bytes:
    import av
    out = io.BytesIO()
    with av.open(io.BytesIO(wav)) as src, av.open(out, "w", format="webm") as dst:
        st = dst.add_stream("libopus", rate=48000)
        res = av.AudioResampler(format="s16", layout="mono", rate=48000)
        for frame in src.decode(audio=0):
            for f in res.resample(frame):
                for p in st.encode(f):
                    dst.mux(p)
        for p in st.encode(None):
            dst.mux(p)
    return out.getvalue()
