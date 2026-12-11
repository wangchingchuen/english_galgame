"""exe 的進入點（launcher.py）：找 port、讀或詢問 API 金鑰、存檔位置；build_exe.py 放進去的檔案。"""
import socket

import build_exe
import launcher


def test_free_port_falls_back_when_taken():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        taken = s.getsockname()[1]
        port = launcher.free_port(taken)
        assert port != taken and port > 0


def test_key_from_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(launcher, "program_dir", lambda: tmp_path / "a" / "b" / "c" / "d" / "prog")
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-test-file\n", encoding="utf-8")
    assert launcher.load_key(tmp_path, ask=lambda _: (_ for _ in ()).throw(AssertionError("不該問")))
    import os
    assert os.environ["ANTHROPIC_API_KEY"] == "sk-ant-test-file"


def test_key_asked_once_and_saved(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(launcher, "program_dir", lambda: tmp_path / "a" / "b" / "c" / "d" / "prog")
    assert launcher.load_key(tmp_path, ask=lambda _: '  "sk-ant-typed"  ')
    assert (tmp_path / ".env").read_text(encoding="utf-8") == "ANTHROPIC_API_KEY=sk-ant-typed\n"
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert not launcher.load_key(empty, ask=lambda _: "")         # 直接按 Enter：跳過，不存檔
    assert not (empty / ".env").exists()


def test_saves_dir_follows_env(tmp_path, monkeypatch):
    import importlib
    from engine import profile
    monkeypatch.setenv("GALGAME_SAVES", str(tmp_path / "s"))
    try:
        assert importlib.reload(profile).SAVE_DIR == tmp_path / "s"
    finally:
        monkeypatch.delenv("GALGAME_SAVES")
        importlib.reload(profile)


def test_build_bundles_game_files_but_no_secrets(monkeypatch):
    monkeypatch.setattr(build_exe, "MODELS", [])          # 測試環境不一定有模型
    files = build_exe.datas()
    names = {src.name for src, _ in files}
    assert "web" in names and "SKILL.md" in names and any(src.suffix == ".md" and "handouts" in str(src) for src, _ in files)
    assert ".env" not in names and not any("saves" in src.parts for src, _ in files)
    a = build_exe.args()
    assert "--onedir" in a and "scenes" in a and "launcher.py" == a[0]
