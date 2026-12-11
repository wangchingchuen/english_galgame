"""本機語音辨識：faster-whisper（CTranslate2，CPU int8）。

瀏覽器按住麥克風錄音（MediaRecorder，webm/opus），放開後把整段上傳到 POST /stt，這裡轉成文字。
- 預設 base.en（141MB）：4～5 秒的話約 0.7 秒辨識完；WHISPER_MODEL=small.en 比較準但約 2 秒
- 不需要網路，Chrome 以外的瀏覽器也能用（Web Speech API 只剩下沒下載模型時的備案）
- prompt：上一句 NPC 說的話，給 Whisper 當上下文，商品名、藥名這類字比較容易聽對

下載模型：python -m ai.stt --download
"""
import io
import os
import threading
import time
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "whisper"
MODEL_NAME = os.getenv("WHISPER_MODEL", "base.en")
THREADS = int(os.getenv("WHISPER_THREADS", "4"))
MAX_BYTES = 5_000_000      # 約 5 分鐘的 opus；按住說話不會超過
MAX_SECONDS = 60


def decode(audio: bytes, sr: int = 16000):
    """任何格式 → 16kHz 單聲道 float32。自己用 PyAV 解碼（faster-whisper 1.2 的 decode_audio 和 av 19 不相容）。"""
    import av
    import numpy as np
    res = av.AudioResampler(format="s16", layout="mono", rate=sr)
    out = []
    with av.open(io.BytesIO(audio), mode="r") as c:
        for frame in c.decode(audio=0):
            for f in res.resample(frame):
                out.append(f.to_ndarray().reshape(-1))
            if sum(map(len, out)) > sr * MAX_SECONDS:
                break
        for f in res.resample(None):   # flush
            out.append(f.to_ndarray().reshape(-1))
    x = np.concatenate(out) if out else np.zeros(0, dtype=np.int16)
    return (x.astype(np.float32) / 32768.0)[: sr * MAX_SECONDS]


class STT:
    def __init__(self, model_dir: Path = MODEL_DIR, name: str = MODEL_NAME):
        self.path = model_dir / name
        self.name = name
        self._model = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        if not (self.path / "model.bin").exists():
            return False
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            return False
        return True

    def info(self) -> dict:
        return {"available": self.available, "engine": f"Whisper {self.name}" if self.available else "browser"}

    def _engine(self):
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel
                self._model = WhisperModel(str(self.path), device="cpu", compute_type="int8", cpu_threads=THREADS)
            return self._model

    def warm(self) -> None:
        """伺服器啟動時先載入模型（約 0.5 秒），第一次按麥克風不用等。"""
        if self.available:
            self._engine()

    def transcribe(self, audio: bytes, prompt: str = "") -> dict:
        """音檔（webm/ogg/wav，什麼格式都可以，由 PyAV 解碼）→ {"text", "seconds", "took"}。"""
        x = decode(audio)
        t0 = time.perf_counter()
        segs, _ = self._engine().transcribe(
            x, language="en", beam_size=1, vad_filter=True, condition_on_previous_text=False,
            initial_prompt=prompt[-200:] or None)
        text = " ".join(s.text.strip() for s in segs).strip()
        return {"text": text, "seconds": round(len(x) / 16000, 2), "took": round(time.perf_counter() - t0, 2)}


def download(name: str = MODEL_NAME) -> Path:
    from faster_whisper.utils import download_model
    dest = MODEL_DIR / name
    download_model(name, output_dir=str(dest))
    return dest


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="本機 Whisper 語音辨識")
    ap.add_argument("--download", action="store_true", help=f"下載模型到 models/whisper/（預設 {MODEL_NAME}）")
    ap.add_argument("--model", default=MODEL_NAME, help="base.en（快）或 small.en（準）")
    ap.add_argument("file", nargs="?", help="辨識一個音檔")
    a = ap.parse_args()
    if a.download:
        print("下載到", download(a.model))
    if a.file:
        print(STT(name=a.model).transcribe(Path(a.file).read_bytes()))
