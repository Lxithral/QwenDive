"""Regression tests for desktop configuration, dispatch and approvals."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from client.config import ROOT, resolve_models_dir
from client.audio_devices import list_clean_input_devices, list_input_devices, load_input_device, save_input_device
from server.action_norm import normalize_planner_actions, uia_to_pixel
from server.approval import contains_sensitive_command, voice_decision
from server.lessons import add_lesson, load_lessons
from server.llm_compat import adapt_chat_payload, build_auth_headers


class ApprovalTests(unittest.TestCase):
    def test_only_standalone_replies_grant_approval(self):
        for reply in ("确认执行。", "好！", " YES "):
            self.assertIs(voice_decision(reply), True)
        for reply in ("不要执行", "不可以", "不行", "不同意", "取消"):
            self.assertIs(voice_decision(reply), False)
        for reply in ("执行什么？", "好像有问题", "yesterday", "可以吗？"):
            self.assertIsNone(voice_decision(reply))

    def test_mixed_batch_checks_every_command(self):
        actions = [{"act": "click"}, {"act": "bg_subtask", "cmd": "Get-Date"}]
        self.assertFalse(contains_sensitive_command(actions))
        actions.append({"act": "bg_subtask", "cmd": "Restart-Computer"})
        self.assertTrue(contains_sensitive_command(actions))


class ConfigTests(unittest.TestCase):
    def test_relative_paths_are_checkout_relative(self):
        for value, expected in (("", "client/models"), ("custom", "custom")):
            with patch.dict(os.environ, QWENDIVE_MODELS_DIR=value):
                self.assertEqual(resolve_models_dir(), ROOT / expected)

    def test_absolute_path_is_preserved(self):
        path = Path.home() / "models"
        with patch.dict(os.environ, QWENDIVE_MODELS_DIR=str(path)):
            self.assertEqual(resolve_models_dir(), path)


@unittest.skipUnless(sys.platform == "win32", "Windows shortcut APIs")
class LauncherTests(unittest.TestCase):
    def test_known_apps_and_focus_fallback(self):
        from client.local_shortcuts import launch_known_app

        with patch("subprocess.Popen") as spawn, patch("os.startfile") as start:
            self.assertTrue(launch_known_app("计算器"))
            self.assertEqual(spawn.call_args.args[0], ["calc.exe"])
            self.assertTrue(launch_known_app("settings"))
            start.assert_called_once_with("ms-settings:")
            self.assertFalse(launch_known_app("unknown window"))
            spawn.assert_called_once()


class LLMCompatTests(unittest.TestCase):
    def test_auth_header_only_when_key_is_set(self):
        self.assertEqual(build_auth_headers(""), {})
        self.assertEqual(build_auth_headers("  "), {})
        self.assertEqual(build_auth_headers(" sk-test "), {"Authorization": "Bearer sk-test"})

    def test_vllm_style_keeps_payload_unchanged(self):
        payload = {
            "model": "Qwen4-35B-A3B-FP8",
            "chat_template_kwargs": {"enable_thinking": False},
            "reasoning_effort": "none",
        }
        self.assertIs(adapt_chat_payload(payload, "vllm"), payload)

    def test_openai_style_uses_top_level_enable_thinking_and_strict_schema(self):
        payload = {
            "model": "qwen4-35b-a3b",
            "chat_template_kwargs": {"enable_thinking": False},
            "reasoning_effort": "none",
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "qwendive_step", "schema": {"type": "object"}},
            },
        }
        adapted = adapt_chat_payload(payload, "openai")
        self.assertIs(adapted["enable_thinking"], False)
        self.assertNotIn("chat_template_kwargs", adapted)
        self.assertNotIn("reasoning_effort", adapted)
        self.assertIs(adapted["response_format"]["json_schema"]["strict"], True)
        self.assertEqual(adapted["response_format"]["json_schema"]["name"], "qwendive_step")
        # The caller's dictionary is left intact.
        self.assertIn("chat_template_kwargs", payload)
        self.assertNotIn("strict", payload["response_format"]["json_schema"])

    def test_openai_style_without_response_format(self):
        adapted = adapt_chat_payload({"model": "qwen4-35b-a3b", "stream": False}, "openai")
        self.assertEqual(adapted, {"model": "qwen4-35b-a3b", "stream": False, "enable_thinking": False})

    def test_deepseek_style_disables_thinking_with_reasoning_effort(self):
        payload = {
            "model": "workbuddy/deepseek-v4.1-flash",
            "chat_template_kwargs": {"enable_thinking": False},
            "reasoning_effort": "high",
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "qwendive_step", "schema": {"type": "object"}},
            },
        }
        adapted = adapt_chat_payload(payload, "deepseek")
        self.assertEqual(adapted["reasoning_effort"], "none")
        self.assertNotIn("enable_thinking", adapted)
        self.assertNotIn("chat_template_kwargs", adapted)
        self.assertIs(adapted["response_format"]["json_schema"]["strict"], True)


class ActionNormTests(unittest.TestCase):
    def test_uia_normalized_to_pixel(self):
        self.assertEqual(uia_to_pixel(153, 1920), 294)
        self.assertEqual(uia_to_pixel(111, 1080), 120)
        self.assertEqual(uia_to_pixel(None, 1920), 0)

    def test_pixel_click_is_converted_to_normalized(self):
        actions = normalize_planner_actions([{"act": "click", "x": 294, "y": 120, "label": "点"}])
        self.assertEqual(actions, [{"act": "click", "x": 153, "y": 111, "label": "点"}])

    def test_type_text_is_recovered_from_shorthand_and_alt_fields(self):
        actions = normalize_planner_actions(
            [
                {"type": "bilibili.com"},
                {"act": "type", "content": "hello"},
                {"act": "type", "text": "ok", "x": 960, "y": 540},
            ]
        )
        self.assertEqual(actions[0], {"act": "type", "text": "bilibili.com"})
        self.assertEqual(actions[1], {"act": "type", "content": "hello", "text": "hello"})
        self.assertEqual(actions[2]["text"], "ok")
        self.assertEqual((actions[2]["x"], actions[2]["y"]), (500, 500))

    def test_empty_type_action_is_dropped(self):
        actions = normalize_planner_actions(
            [{"act": "type", "x": 391, "y": 69}, {"act": "hotkey", "keys": ["enter"]}]
        )
        self.assertEqual(actions, [{"act": "hotkey", "keys": ["enter"]}])

    def test_shorthand_click_list_uses_pixel_conversion(self):
        actions = normalize_planner_actions([{"click": [960, 540]}])
        self.assertEqual(actions, [{"act": "click", "x": 500, "y": 500}])

    def test_type_zero_coords_are_dropped_and_url_after_ctrl_l_gets_enter(self):
        actions = normalize_planner_actions(
            [
                {"act": "hotkey", "keys": ["ctrl", "l"]},
                {"act": "type", "text": "bilibili.com", "x": 0, "y": 0},
            ]
        )
        self.assertEqual(actions[0], {"act": "hotkey", "keys": ["ctrl", "l"]})
        self.assertEqual(actions[1]["text"], "bilibili.com")
        self.assertNotIn("x", actions[1])
        self.assertIs(actions[1]["press_enter"], True)


class LessonsTests(unittest.TestCase):
    def test_add_dedupe_and_persist(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lessons.json"
            self.assertEqual(load_lessons(path), [])
            add_lesson("打开网址时点击地址栏左侧空白处，不要点中间", path)
            add_lesson("  打开网址时点击地址栏左侧空白处，不要点中间 ", path)
            add_lesson("打开B站直接用 bilibili.com", path)
            lessons = load_lessons(path)
            self.assertEqual(len(lessons), 2)
            self.assertIn("打开B站直接用 bilibili.com", lessons)


class AudioDeviceTests(unittest.TestCase):
    def test_list_input_devices_filters_and_labels(self):
        devices = [
            {"name": "Speakers", "max_input_channels": 0, "hostapi": 0},
            {"name": "USB Mic", "max_input_channels": 1, "hostapi": 1},
            {"name": "Line In", "max_input_channels": 2, "hostapi": 0},
        ]
        host_apis = [{"name": "MME"}, {"name": "WASAPI"}]
        self.assertEqual(
            list_input_devices(devices, host_apis),
            [
                {"index": 1, "name": "USB Mic", "label": "1: USB Mic [WASAPI]"},
                {"index": 2, "name": "Line In", "label": "2: Line In [MME]"},
            ],
        )

    def test_input_device_roundtrip(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            self.assertIsNone(load_input_device(path))
            save_input_device(5, "USB Mic", path)
            self.assertEqual(load_input_device(path), 5)
            save_input_device(None, "", path)
            self.assertIsNone(load_input_device(path))

    def test_clean_list_default_plus_unique_wasapi_endpoints(self):
        devices = [
            {"name": "默认 MME", "max_input_channels": 1, "hostapi": 0},
            {"name": "麦克风 (Steam Streaming Microphone)", "max_input_channels": 1, "hostapi": 1},
            {"name": "阵列麦克风 (AMD Audio Device)", "max_input_channels": 2, "hostapi": 1},
            {"name": "阵列麦克风 (AMD Audio Device)", "max_input_channels": 1, "hostapi": 0},
            {"name": "立体声混音", "max_input_channels": 2, "hostapi": 0},
            {"name": "扬声器", "max_input_channels": 0, "hostapi": 1},
        ]
        host_apis = [{"name": "MME"}, {"name": "Windows WASAPI"}]
        self.assertEqual(
            list_clean_input_devices(devices, host_apis),
            [
                {"key": "default", "label": "默认麦克风", "device": None, "name": "默认麦克风"},
                {"key": "dev:1", "label": "麦克风 (Steam Streaming Microphone)", "device": 1, "name": "麦克风 (Steam Streaming Microphone)"},
                {"key": "dev:2", "label": "阵列麦克风 (AMD Audio Device)", "device": 2, "name": "阵列麦克风 (AMD Audio Device)"},
            ],
        )
