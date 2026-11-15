"""語音測試：切句、WAV 格式、沒有模型時的備援、WebSocket 語音事件（用假的 TTS，不跑模型）。"""
import io
import wave

import numpy as np
from fastapi.testclient import TestClient

import server
from ai.tts import EMOTION_SPEED, TTS, split_sentences, to_wav


def test_split_sentences():
    assert split_sentences("Hi there! Welcome to Maple Corner Market. Let me know.") == \
        ["Hi there!", "Welcome to Maple Corner Market.", "Let me know."]
    assert split_sentences("Oh. Sorry, we're out of oat milk.") == ["Oh. Sorry, we're out of oat milk."]
    assert split_sentences("Line one is here.\nLine two is here.") == ["Line one is here.", "Line two is here."]
    assert split_sentences("Okay!") == ["Okay!"]
    # 第一句太長：在第一個逗號切開，讓第一段很快就能播
    assert split_sentences("I'm sorry, we're out of oat milk right now. Would you like 2% milk?") == \
        ["I'm sorry,", "we're out of oat milk right now.", "Would you like 2% milk?"]
    assert split_sentences("Great! You've got a dozen eggs.")[0] == "Great!"
    assert split_sentences("") == []


def test_wav_is_valid_pcm():
    data = to_wav(np.sin(np.linspace(0, 100, 24000)).astype("float32"), 24000)
    with wave.open(io.BytesIO(data)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 24000, 24000)


def test_unavailable_without_model_files(tmp_path):
    t = TTS(model_dir=tmp_path)
    assert not t.available and t.info()["engine"] == "browser"


def test_emotion_changes_cache_key():
    assert EMOTION_SPEED["sorry"] < 1 < EMOTION_SPEED["happy"]
    assert TTS.key("Hi!", "af_heart", 0.9) != TTS.key("Hi!", "af_heart", 1.06)


class FakeTTS:
    available = True

    def __init__(self):
        self.calls, self.store = [], {}

    def info(self):
        return {"available": True, "default": "af_heart", "voices": [{"id": "af_heart", "label": "Heart"}],
                "engine": "fake"}

    def synth(self, text, voice=None, emotion="neutral", speed_scale=1.0):
        self.calls.append((text, voice, emotion))
        k = f"k{len(self.calls)}"
        self.store[k] = b"RIFF-fake"
        return k, self.store[k]

    def get(self, key):
        return self.store.get(key)

    def warm(self, lines, voice=None, speed_scale=1.0):
        pass


def test_websocket_sends_voice_per_sentence(monkeypatch, tmp_path):
    fake = FakeTTS()
    monkeypatch.setattr(server, "tts", fake)
    monkeypatch.setattr(server, "profile", server.Profile(tmp_path / "p.json"))
    with TestClient(server.app) as c, c.websocket_connect("/ws") as ws:
        assert ws.receive_json()["tts"]["engine"] == "fake"
        ws.send_json({"type": "start", "provider": "ollama", "voice_on": True, "voice": "af_heart"})
        assert ws.receive_json()["type"] == "scene"
        assert ws.receive_json()["type"] == "state"
        greet = ws.receive_json()
        assert greet["type"] == "clerk" and greet["id"] == 1
        voices = [ws.receive_json() for _ in range(3)]  # 開場白 3 句
        assert [v["seq"] for v in voices] == [0, 1, 2] and voices[-1]["last"] and voices[0]["id"] == 1
        assert all(e == "happy" and v == "af_heart" for _, v, e in fake.calls)
        assert c.get(voices[0]["url"]).content == b"RIFF-fake"
        assert c.get("/tts/missing.wav").status_code == 404


def test_websocket_no_voice_when_muted(monkeypatch, tmp_path):
    fake = FakeTTS()
    monkeypatch.setattr(server, "tts", fake)
    monkeypatch.setattr(server, "profile", server.Profile(tmp_path / "p.json"))
    with TestClient(server.app) as c, c.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "start", "provider": "ollama", "voice_on": False})
        ws.receive_json(), ws.receive_json(), ws.receive_json()
        ws.send_json({"type": "end"})  # 下一個訊息應該是 evaluating，而不是 voice
        assert ws.receive_json()["type"] == "evaluating"
        assert fake.calls == []
