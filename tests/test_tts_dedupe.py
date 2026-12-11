"""Kokoro 一次只跑一句：兩個請求同時要同一句（例如開場白正在背景預先生成），只生成一次。用假的引擎。"""
import threading
import time

import numpy as np

import ai.tts as tts_mod
from ai.tts import TTS


def slow_tts(monkeypatch, tmp_path, made: list, seconds: float = 0.2) -> TTS:
    t = TTS(model_dir=tmp_path)

    class Engine:
        def create(self, text, voice, speed, lang):
            made.append(text)
            time.sleep(seconds)
            return np.zeros(2400, dtype=np.float32), 24000
    monkeypatch.setattr(t, "_engine", lambda: Engine())
    wav = tts_mod.to_wav
    monkeypatch.setattr(tts_mod, "to_wav", lambda *a: (time.sleep(0.05), wav(*a))[1])   # 寫快取前還有一段時間
    return t


def test_same_sentence_waits_instead_of_generating_twice(monkeypatch, tmp_path):
    made, out = [], []
    t = slow_tts(monkeypatch, tmp_path, made)
    th = [threading.Thread(target=lambda: out.append(t.synth("Sure!", "af_heart", "happy"))) for _ in range(2)]
    for x in th:
        x.start()
    for x in th:
        x.join()
    assert made == ["Sure!"] and out[0] == out[1]

