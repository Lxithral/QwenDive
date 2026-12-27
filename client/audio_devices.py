"""Microphone listing and persisted input-device settings for QwenDive."""
from __future__ import annotations

import json
from pathlib import Path

SETTINGS_PATH = Path.home() / ".qwendive" / "settings.json"


def list_input_devices(devices, host_apis) -> list[dict]:
    """Return [{index, name, label}] for every input-capable sounddevice device."""
    out: list[dict] = []
    for index, dev in enumerate(devices):
        try:
            channels = int(dev.get("max_input_channels", 0) or 0)
        except (TypeError, ValueError):
            channels = 0
        if channels < 1:
            continue
        name = str(dev.get("name", "")).strip() or f"输入设备 {index}"
        api_name = ""
        try:
            api_idx = int(dev.get("hostapi", -1))
            if 0 <= api_idx < len(host_apis):
                api_name = str(host_apis[api_idx].get("name", "")).strip()
        except (TypeError, ValueError):
            pass
        label = f"{index}: {name}" + (f" [{api_name}]" if api_name else "")
        out.append({"index": index, "name": name, "label": label})
    return out


def list_clean_input_devices(devices, host_apis) -> list[dict]:
    """Windows-settings-like picker: 默认麦克风 + unique active WASAPI capture endpoints."""
    out: list[dict] = [{"key": "default", "label": "默认麦克风", "device": None, "name": "默认麦克风"}]
    seen: set[str] = set()
    candidates: list[tuple[int, dict, str]] = []
    for index, dev in enumerate(devices):
        try:
            channels = int(dev.get("max_input_channels", 0) or 0)
        except (TypeError, ValueError):
            channels = 0
        if channels < 1:
            continue
        api_name = ""
        try:
            api_idx = int(dev.get("hostapi", -1))
            if 0 <= api_idx < len(host_apis):
                api_name = str(host_apis[api_idx].get("name", ""))
        except (TypeError, ValueError):
            pass
        candidates.append((index, dev, api_name))
    for index, dev, api_name in candidates:
        if "WASAPI" not in api_name.upper():
            continue
        name = str(dev.get("name", "")).strip() or f"输入设备 {index}"
        if name in seen:
            continue
        seen.add(name)
        out.append({"key": f"dev:{index}", "label": name, "device": index, "name": name})
    if len(out) == 1:
        for index, dev, _api in candidates:
            name = str(dev.get("name", "")).strip() or f"输入设备 {index}"
            if name in seen:
                continue
            seen.add(name)
            out.append({"key": f"dev:{index}", "label": name, "device": index, "name": name})
    return out


def _load(path: Path | None = None) -> dict:
    p = Path(path) if path is not None else SETTINGS_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def load_input_device(path: Path | None = None) -> int | None:
    value = _load(path).get("input_device")
    if isinstance(value, int) and value >= 0:
        return value
    return None


def save_input_device(index: int | None, name: str = "", path: Path | None = None) -> None:
    p = Path(path) if path is not None else SETTINGS_PATH
    data = _load(p)
    if index is None:
        data.pop("input_device", None)
        data.pop("input_device_name", None)
    else:
        data["input_device"] = int(index)
        data["input_device_name"] = str(name)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
