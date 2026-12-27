"""Regression tests for desktop configuration, dispatch and approvals."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from client.config import ROOT, resolve_models_dir
from server.approval import contains_sensitive_command, voice_decision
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
