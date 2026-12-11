"""雙擊就開始玩：找一個空的 port、啟動遊戲 server、自動打開瀏覽器。PyInstaller 打包成 exe 的進入點。

- 玩家檔案存在 %APPDATA%\\StudyAbroadGalgame\\saves（不放在程式資料夾裡，更新或搬動程式不會弄丟進度）
- API 金鑰：依序找「exe 旁邊（和上面三層）的 .env」「%APPDATA%\\StudyAbroadGalgame\\.env」；都沒有就在這個視窗問一次，
  存到 %APPDATA% 那一份（不會打包進 exe，把遊戲資料夾分享給別人也不會把金鑰一起送出去）
- 關掉這個黑色視窗 = 結束遊戲

開發時也可以直接跑：python launcher.py
"""
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

APP = "StudyAbroadGalgame"
PREFERRED_PORT = 8770     # 固定的 port：瀏覽器記得的設定（聲音、音量）才會留著；被占用就隨便找一個空的


def app_home() -> Path:
    base = os.getenv("APPDATA") or str(Path.home())
    home = Path(base) / APP
    home.mkdir(parents=True, exist_ok=True)
    return home


def program_dir() -> Path:
    """exe 所在的資料夾（開發時是專案資料夾）。"""
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent


def free_port(preferred: int = PREFERRED_PORT) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("找不到可以用的 port")


def load_key(home: Path, ask=input) -> bool:
    """讀 .env；沒有金鑰就問一次並存起來。回傳有沒有金鑰。"""
    from dotenv import load_dotenv
    prog = program_dir()
    # exe 旁邊和上面幾層（dist/ 在專案資料夾裡的時候會找到專案的 .env）、再來是 %APPDATA% 那一份
    for env in [d / ".env" for d in (prog, *list(prog.parents)[:3])] + [home / ".env"]:
        if env.exists():
            load_dotenv(env, override=False)
    if os.getenv("ANTHROPIC_API_KEY"):
        return True
    print("第一次開始玩：需要 Claude API 金鑰（到 https://console.anthropic.com/ 的 API Keys 建立）。")
    print("貼上金鑰後按 Enter（直接按 Enter 跳過：可以看選單，但角色不會說話）：")
    key = ask("> ").strip().strip('"')
    if not key:
        return False
    (home / ".env").write_text(f"ANTHROPIC_API_KEY={key}\n", encoding="utf-8")
    os.environ["ANTHROPIC_API_KEY"] = key
    print(f"已存到 {home / '.env'}（以後不用再輸入；要換金鑰就刪掉這個檔案）\n")
    return True


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    home = app_home()
    os.environ.setdefault("GALGAME_SAVES", str(home / "saves"))
    print("🎓 Study Abroad — 留學生活英文遊戲\n")
    load_key(home)
    print("載入中（第一次開啟語音模型要幾秒鐘）…")

    import uvicorn
    import server            # 匯入時才讀 GALGAME_SAVES、金鑰

    port = free_port()
    config = uvicorn.Config(server.app, host="127.0.0.1", port=port, log_level="warning")
    srv = uvicorn.Server(config)
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    while not srv.started:
        if not t.is_alive():
            input("遊戲沒有啟動成功（看上面的錯誤訊息）。按 Enter 關閉…")
            return
        time.sleep(0.1)
    url = f"http://127.0.0.1:{port}/"
    print(f"\n✅ 遊戲開好了：{url}（瀏覽器沒有自己打開的話，把這個網址貼到瀏覽器）")
    print(f"   存檔：{os.environ['GALGAME_SAVES']}")
    print("   玩完關掉這個視窗就好。\n")
    if not os.getenv("GALGAME_NO_BROWSER"):
        webbrowser.open(url)
    try:
        while t.is_alive():
            t.join(0.5)
    except KeyboardInterrupt:
        srv.should_exit = True


if __name__ == "__main__":
    main()
