"""Planner action normalization.

The planner prompt asks the model for coordinates in pixels of the 1920x1080
screenshot it receives. The Windows client still consumes normalized 0..1000
coordinates, so actions are converted here in one place.
"""
from __future__ import annotations

import re
from typing import Any

ACTION_TYPES = [
    "focus_window", "open_app", "click", "double_click", "right_click", "type",
    "hotkey", "scroll", "wait", "annotate", "callout", "bg_subtask", "recall_memory",
]

SCREEN_PIXEL_W = 1920
SCREEN_PIXEL_H = 1080

_ALT_TEXT_KEYS = ("content", "value", "input", "url", "query", "string")
_URL_LIKE = re.compile(r"^(?:https?://|www\.)\S+$|^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:/\S*)?$", re.I)


def uia_to_pixel(value: Any, span: int) -> int:
    """Convert a client UIA coordinate (0..1000) into screenshot pixels."""
    try:
        return int(round(float(value) * span / 1000.0))
    except (TypeError, ValueError):
        return 0


def _pixel_to_norm(value: Any, span: int) -> int:
    """Convert a screenshot pixel coordinate into the client's 0..1000 space."""
    try:
        pixels = float(value)
    except (TypeError, ValueError):
        return 500
    return max(0, min(1000, int(round(pixels * 1000.0 / span))))


def normalize_planner_actions(raw_actions: Any) -> list[dict[str, Any]]:
    """Normalize shorthand actions, repair `type` text and convert pixels -> 0..1000."""
    if not isinstance(raw_actions, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_actions:
        if not isinstance(item, dict):
            continue
        if item.get("act"):
            action = dict(item)
        else:
            action = None
            for name in ACTION_TYPES:
                if name not in item:
                    continue
                action = dict(item)
                value = action.pop(name)
                action["act"] = name
                if name == "open_app" and isinstance(value, str):
                    action.setdefault("app", value)
                elif name == "type":
                    if isinstance(value, str):
                        action.setdefault("text", value)
                    elif isinstance(value, dict):
                        for key, val in value.items():
                            action.setdefault(key, val)
                elif name == "wait" and isinstance(value, (int, float)):
                    action.setdefault("ms", int(value))
                elif name == "hotkey" and isinstance(value, list):
                    action.setdefault("keys", value)
                elif isinstance(value, (list, tuple)) and len(value) >= 2:
                    action.setdefault("x", value[0])
                    action.setdefault("y", value[1])
                break
            if action is None:
                continue

        act = str(action.get("act", "")).strip().lower()
        action["act"] = act
        if act == "type":
            if not str(action.get("text") or "").strip():
                for alt in _ALT_TEXT_KEYS:
                    candidate = action.get(alt)
                    if isinstance(candidate, str) and candidate.strip():
                        action["text"] = candidate
                        break
            if not str(action.get("text") or "").strip():
                continue
            # A (0,0) coordinate is a placeholder on type actions, not a click target.
            if not action.get("x") and not action.get("y"):
                action.pop("x", None)
                action.pop("y", None)

        for axis, span in (("x", SCREEN_PIXEL_W), ("y", SCREEN_PIXEL_H)):
            if action.get(axis) is not None:
                action[axis] = _pixel_to_norm(action[axis], span)
        out.append(action)

    # "ctrl+l" focuses the browser address bar: a following URL-like type should hit Enter.
    for index, action in enumerate(out):
        if action.get("act") != "type" or index == 0 or action.get("press_enter"):
            continue
        prev = out[index - 1]
        keys = [str(k).lower() for k in (prev.get("keys") or [])] if prev.get("act") == "hotkey" else []
        if "ctrl" in keys and "l" in keys and _URL_LIKE.match(str(action.get("text") or "").strip()):
            action["press_enter"] = True
    return out
