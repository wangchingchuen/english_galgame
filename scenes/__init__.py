"""所有場景的註冊表。新增場景：寫好 scenes/<id>/SKILL.md 和 scene.py，再加到 _MODULES。"""
from importlib import import_module

from .base import SceneDef, run_tool

_MODULES = ["supermarket", "classroom", "midterm", "final", "cafe", "loan", "party", "groupwork", "date", "clinic", "police", "phone", "dorm"]  # 場景選單的順序（突發事件只在發生時出現）
_cache: dict[str, SceneDef] = {}


def get(scene_id: str) -> SceneDef:
    if scene_id not in _MODULES:
        raise KeyError(f"沒有這個場景：{scene_id}")
    if scene_id not in _cache:
        _cache[scene_id] = import_module(f"scenes.{scene_id}.scene").SCENE
    return _cache[scene_id]


def all_scenes() -> list[SceneDef]:
    return [get(s) for s in _MODULES]


__all__ = ["SceneDef", "run_tool", "get", "all_scenes"]
