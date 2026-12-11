"""打包成 Windows 程式：python build_exe.py → dist/StudyAbroad/StudyAbroad.exe（雙擊就開始玩）。

用資料夾版（onedir）不用單一檔案（onefile）：語音模型將近 500MB，單一檔案每次開啟都要先解壓縮到暫存資料夾，很慢。
放進去的東西：網頁（web/）、場景規則和講義（scenes/ 的非程式檔案）、語音合成 Kokoro（完整版）、
語音辨識 Whisper base.en。API 金鑰不會放進去（launcher.py 第一次開啟時才問）。

需要：pip install pyinstaller；models/ 裡要有模型（python -m ai.tts --download、python -m ai.stt --download）。
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "StudyAbroad"
MODELS = ["models/kokoro/kokoro-v1.0.onnx", "models/kokoro/voices-v1.0.bin", "models/whisper/base.en"]
# 動態匯入或帶資料檔的套件：整包收進去
COLLECT = ["scenes", "uvicorn", "kokoro_onnx", "espeakng_loader", "phonemizer", "language_tags", "faster_whisper",
           "ctranslate2", "onnxruntime", "tokenizers", "av"]
# 遊戲用不到、但環境裡有就會被拉進來的大套件（~250MB）
EXCLUDE = ["tkinter", "matplotlib", "pytest", "mcp", "IPython", "notebook", "torch", "tensorflow",
           "numba", "llvmlite", "scipy", "pandas", "duckdb", "PIL", "sklearn"]
# Anaconda 把這些 DLL 放在 Library/bin，PyInstaller 找不到或抓到 PATH 上別的程式的版本
# （sqlite3 是超市的資料庫、ffi 是 ctypes、OpenSSL 版本不合 _ssl 會載入失敗）
CONDA_DLLS = ["libssl-3-x64.dll", "libcrypto-3-x64.dll", "sqlite3.dll", "ffi.dll", "ffi-7.dll", "ffi-8.dll", "libmpdec-4.dll", "libbz2.dll", "libexpat.dll",
              "liblzma.dll", "zlib.dll"]


def datas() -> list[tuple[Path, str]]:
    out = [(ROOT / "web", "web")]
    for f in (ROOT / "scenes").rglob("*"):
        if f.is_file() and f.suffix not in (".py", ".pyc") and "__pycache__" not in f.parts:
            out.append((f, f.parent.relative_to(ROOT).as_posix()))
    for m in MODELS:
        src = ROOT / m
        if not src.exists():
            sys.exit(f"缺少模型：{m}（先下載，見檔案開頭的說明）")
        out.append((src, m if src.is_dir() else Path(m).parent.as_posix()))
    return out


def args() -> list[str]:
    a = ["launcher.py", "--name", NAME, "--onedir", "--console", "--noconfirm", "--clean",
         "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build")]
    for src, dest in datas():
        a += ["--add-data", f"{src}{';'}{dest}"]
    lib = Path(sys.base_prefix) / "Library" / "bin"
    for dll in CONDA_DLLS:
        if (lib / dll).exists():
            a += ["--add-binary", f"{lib / dll};."]
    for pkg in COLLECT:
        a += ["--collect-all", pkg]
    for pkg in EXCLUDE:
        a += ["--exclude-module", pkg]
    icon = ROOT / "web" / "icon.ico"
    if icon.exists():
        a += ["--icon", str(icon)]
    return a


def main():
    import os
    import PyInstaller.__main__
    lib = Path(sys.base_prefix) / "Library" / "bin"
    if lib.exists():                       # 找相依 DLL 時先找 Anaconda 自己的
        os.environ["PATH"] = f"{lib}{os.pathsep}{os.environ['PATH']}"
    PyInstaller.__main__.run(args())
    out = ROOT / "dist" / NAME
    (out / "說明.txt").write_text(
        "雙擊 StudyAbroad.exe 開始玩（會打開一個黑色視窗和瀏覽器，玩完關掉黑色視窗就好）。\n"
        "第一次開啟會問 Claude API 金鑰，存在 %APPDATA%\\StudyAbroadGalgame\\.env。\n"
        "存檔在 %APPDATA%\\StudyAbroadGalgame\\saves。\n"
        "整個資料夾要放在一起，不能只複製 exe。\n", encoding="utf-8-sig")
    shutil.rmtree(ROOT / "build", ignore_errors=True)
    print(f"完成：{out / (NAME + '.exe')}")


if __name__ == "__main__":
    main()
