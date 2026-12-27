"""Persistent user-taught rules ("lessons") for the QwenDive planner."""
from __future__ import annotations

import json
import threading
from pathlib import Path

MAX_LESSONS = 40
DEFAULT_PATH = Path.home() / ".qwendive" / "lessons.json"
_LOCK = threading.Lock()


def _path(path: Path | None) -> Path:
    return Path(path) if path is not None else DEFAULT_PATH


def load_lessons(path: Path | None = None) -> list[str]:
    try:
        data = json.loads(_path(path).read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(data, dict):
        data = data.get("lessons", [])
    if not isinstance(data, list):
        return []
    return [str(item).strip() for item in data if str(item).strip()]


def add_lesson(text: str, path: Path | None = None) -> list[str]:
    lesson = " ".join(str(text or "").split())[:240]
    target = _path(path)
    with _LOCK:
        lessons = load_lessons(target)
        if not lesson:
            return lessons
        if any(lesson == old or lesson in old or old in lesson for old in lessons):
            return lessons
        lessons.append(lesson)
        lessons = lessons[-MAX_LESSONS:]
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(lessons, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass
        return lessons
