"""Maya 的聲音：本機神經網路 TTS（Kokoro，ONNX 版，CPU 執行）。

- 台詞拆成句子，一句一句生成，第一句好了畫面就能開始播，不用等整段
- 店員 Agent 選的 emotion 會影響語速（Kokoro 沒有音調參數，只調速度）
- 生成過的句子放在記憶體快取，同一句不重做
- 模型檔不在或載入失敗時 available=False，畫面會改用瀏覽器內建語音

下載模型：python -m ai.tts --download
"""
import argparse
import hashlib
import io
import os
import re
import threading
import time
import urllib.request
import wave
from collections import OrderedDict
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "kokoro"
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_FILE = os.getenv("TTS_MODEL", "kokoro-v1.0.onnx")  # 也可以用 kokoro-v1.0.int8.onnx（92MB，音質略差）
VOICES_FILE = "voices-v1.0.bin"

# Kokoro 的美式女聲（可以在標題畫面切換）
VOICES = [("af_heart", "Heart（溫暖）"), ("af_bella", "Bella（明亮）"), ("af_sarah", "Sarah（沉穩）"),
          ("af_sky", "Sky（輕快）"), ("af_nicole", "Nicole（輕聲）")]
DEFAULT_VOICE = os.getenv("TTS_VOICE", "af_heart")
# 其他角色的固定聲音（寫在各場景 SKILL.md 的 voice:），例如教授用 am_michael
NPC_VOICES = {"am_michael", "am_adam", "am_eric", "am_liam", "bm_george", "bm_lewis", "bm_daniel",
              "bf_emma", "bf_isabella", "af_nova", "af_river"}

EMOTION_SPEED = {"neutral": 1.0, "happy": 1.06, "surprised": 1.1, "thinking": 0.94,
                 "sorry": 0.9, "confused": 0.92}

# 筆電 CPU（P 核 + E 核）實測：執行緒開到 4 最快，用預設值反而慢 2 倍以上
THREADS = int(os.getenv("TTS_THREADS", "4"))
CACHE_SIZE = 256


def split_sentences(text: str, first_max: int = 36) -> list[str]:
    """切成句子；太短的片段（例如 "Oh."）併到下一句，避免語氣斷斷續續。

    第一段越短越早出聲（生成時間大約跟長度成正比），所以第一句太長時在第一個逗號切開：
    "I'm sorry, we're out of oat milk." → "I'm sorry," + "we're out of oat milk."
    後面的句子在第一段播放時生成。"""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", text or "") if p.strip()]
    out: list[str] = []
    carry = ""
    for p in parts:
        p = f"{carry} {p}".strip() if carry else p
        if len(p) < (4 if not out else 8):  # 第一段允許 "Great!" 這種短句單獨先播
            carry = p
            continue
        carry = ""
        if not out and len(p) > first_max:
            m = re.search(r",\s+", p[4:first_max])
            if m:
                cut = 4 + m.end()
                out += [p[:cut].strip(), p[cut:].strip()]
                continue
        out.append(p)
    if carry:
        if out:
            out[-1] = f"{out[-1]} {carry}"
        else:
            out.append(carry)
    return out


def to_wav(samples, sr: int) -> bytes:
    import numpy as np
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)
    return buf.getvalue()


class TTS:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.model_dir = model_dir
        self._kokoro = None
        self._load_error: str | None = None
        self._load_lock = threading.Lock()
        self._run_lock = threading.Lock()  # 一次只跑一句（同時跑兩句兩句都變慢）
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self.voice_ids = {v for v, _ in VOICES} | NPC_VOICES

    @property
    def files_ready(self) -> bool:
        return (self.model_dir / MODEL_FILE).exists() and (self.model_dir / VOICES_FILE).exists()

    @property
    def available(self) -> bool:
        return self.files_ready and self._load_error is None

    def info(self) -> dict:
        return {"available": self.available, "default": DEFAULT_VOICE,
                "voices": [{"id": v, "label": label} for v, label in VOICES],
                "engine": f"Kokoro ({MODEL_FILE})" if self.available else "browser"}

    def _engine(self):
        with self._load_lock:
            if self._kokoro is None and self._load_error is None:
                try:
                    import onnxruntime as ort
                    from kokoro_onnx import Kokoro
                    so = ort.SessionOptions()
                    so.intra_op_num_threads = THREADS
                    so.inter_op_num_threads = 1
                    sess = ort.InferenceSession(str(self.model_dir / MODEL_FILE), so,
                                                providers=["CPUExecutionProvider"])
                    self._kokoro = Kokoro.from_session(sess, str(self.model_dir / VOICES_FILE))
                except Exception as e:  # 套件沒裝、檔案壞掉 → 改用瀏覽器語音
                    self._load_error = f"{type(e).__name__}: {e}"
                    print(f"[tts] 無法載入 Kokoro，改用瀏覽器語音：{self._load_error}")
            return self._kokoro

    @staticmethod
    def key(text: str, voice: str, speed: float) -> str:
        return hashlib.sha1(f"{voice}|{speed:.2f}|{text}".encode()).hexdigest()[:20]

    def get(self, key: str) -> bytes | None:
        return self._cache.get(key)

    def synth(self, text: str, voice: str = DEFAULT_VOICE, emotion: str = "neutral",
              speed_scale: float = 1.0) -> tuple[str, bytes]:
        """生成一句話的 WAV。回傳 (快取 key, 音檔)。會阻塞，請在 thread 裡呼叫。"""
        voice = voice if voice in self.voice_ids else DEFAULT_VOICE
        speed = round(EMOTION_SPEED.get(emotion, 1.0) * speed_scale, 2)
        k = self.key(text, voice, speed)
        if k in self._cache:
            self._cache.move_to_end(k)
            return k, self._cache[k]
        engine = self._engine()
        if engine is None:
            raise RuntimeError(self._load_error or "TTS not available")
        with self._run_lock:
            if k in self._cache:   # 等鎖的時候，同一句已經被別的請求做好了（例如背景預先生成的開場白）
                return k, self._cache[k]
            samples, sr = engine.create(text, voice=voice, speed=speed, lang="en-us")
            data = to_wav(samples, sr)
            self._cache[k] = data   # 在鎖裡寫入：下一個等鎖的同一句才看得到
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        return k, data

    def warm(self, lines: list[tuple[str, str]], voice: str = DEFAULT_VOICE, speed_scale: float = 1.0):
        """背景先把固定台詞做好（開場白、聽不懂中文的回覆）。"""
        if not self.files_ready:
            return
        for text, emotion in lines:
            for s in split_sentences(text):
                try:
                    self.synth(s, voice, emotion, speed_scale)
                except Exception:
                    return


def download():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name in (MODEL_FILE, VOICES_FILE):
        dest = MODEL_DIR / name
        if dest.exists():
            print(f"已存在 {dest}")
            continue
        print(f"下載 {name} …")
        urllib.request.urlretrieve(RELEASE + name, dest)
    print("完成")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Kokoro TTS：下載模型、產生試聽檔")
    ap.add_argument("--download", action="store_true", help="下載模型檔到 models/kokoro/")
    ap.add_argument("--samples", action="store_true", help="每種聲音產生一段試聽檔到 models/samples/")
    args = ap.parse_args()
    if args.download:
        download()
    if args.samples:
        tts, out = TTS(), MODEL_DIR.parent / "samples"
        out.mkdir(exist_ok=True)
        line = "Hi there! Welcome to Maple Corner Market. Let me know if you need help finding anything."
        for v, label in VOICES:
            t = time.perf_counter()
            _, data = tts.synth(line, v)
            (out / f"{v}.wav").write_bytes(data)
            print(f"{label}: {out / f'{v}.wav'}（{time.perf_counter() - t:.1f}s）")
