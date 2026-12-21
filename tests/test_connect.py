"""Tests for core/connect.py — LLM provider connections."""

import os
import importlib
import unittest
from unittest.mock import patch, MagicMock

from core.connect import (
    get_llm,
    get_json_llm,
    get_recommended_llm,
    RECOMMENDED_CONFIGS,
    DEFAULT_ADVANCED_MODEL,
    DEFAULT_FAST_MODEL,
    model_for,
)


class TestGetLlm(unittest.TestCase):
    """Tests for get_llm factory function."""

    @patch("core.connect.ChatOpenAI")
    def test_openai_provider(self, mock_chat):
        mock_chat.return_value = MagicMock()
        result = get_llm(provider="openai", temperature=0.5)
        mock_chat.assert_called_once()
        call_kwargs = mock_chat.call_args
        self.assertEqual(call_kwargs.kwargs["model"], DEFAULT_FAST_MODEL)
        self.assertEqual(call_kwargs.kwargs["temperature"], 0.5)
        self.assertEqual(call_kwargs.kwargs["timeout"], 60.0)
        self.assertEqual(call_kwargs.kwargs["max_retries"], 1)

    @patch("core.connect.ChatOpenAI")
    def test_openai_advanced_provider(self, mock_chat):
        mock_chat.return_value = MagicMock()
        result = get_llm(provider="openai-advanced", temperature=0)
        call_kwargs = mock_chat.call_args
        self.assertEqual(call_kwargs.kwargs["model"], "gpt-5.2")
        self.assertEqual(call_kwargs.kwargs["timeout"], 60.0)
        self.assertEqual(call_kwargs.kwargs["max_retries"], 1)

    @patch("core.connect.ChatOpenAI")
    def test_openai_with_max_tokens(self, mock_chat):
        mock_chat.return_value = MagicMock()
        get_llm(provider="openai", max_tokens=100)
        call_kwargs = mock_chat.call_args
        self.assertEqual(call_kwargs.kwargs["max_tokens"], 100)

    @patch("core.connect.ChatOpenAI")
    def test_openai_without_max_tokens(self, mock_chat):
        mock_chat.return_value = MagicMock()
        get_llm(provider="openai")
        call_kwargs = mock_chat.call_args
        self.assertNotIn("max_tokens", call_kwargs.kwargs)

    @patch("core.connect.ChatOpenAI")
    def test_openai_advanced_with_max_tokens(self, mock_chat):
        mock_chat.return_value = MagicMock()
        get_llm(provider="openai-advanced", max_tokens=200)
        call_kwargs = mock_chat.call_args
        self.assertEqual(call_kwargs.kwargs["max_tokens"], 200)

    def test_ollama_provider_removed(self):
        with self.assertRaises(ValueError):
            get_llm(provider="ollama")

    def test_unknown_provider_raises(self):
        with self.assertRaises(ValueError) as ctx:
            get_llm(provider="unknown")
        self.assertIn("unknown", str(ctx.exception).lower())


class TestGetJsonLlm(unittest.TestCase):
    """Tests for get_json_llm factory function."""

    @patch("core.connect.ChatOpenAI")
    def test_openai_json_mode(self, mock_chat):
        mock_chat.return_value = MagicMock()
        get_json_llm(provider="openai", temperature=0)
        call_kwargs = mock_chat.call_args
        self.assertEqual(call_kwargs.kwargs["model"], DEFAULT_FAST_MODEL)
        self.assertEqual(call_kwargs.kwargs["timeout"], 60.0)
        self.assertEqual(call_kwargs.kwargs["max_retries"], 1)
        self.assertEqual(
            call_kwargs.kwargs["model_kwargs"],
            {"response_format": {"type": "json_object"}},
        )

    @patch("core.connect.ChatOpenAI")
    def test_openai_advanced_json_mode(self, mock_chat):
        mock_chat.return_value = MagicMock()
        get_json_llm(provider="openai-advanced")
        call_kwargs = mock_chat.call_args
        self.assertEqual(call_kwargs.kwargs["model"], "gpt-5.2")
        self.assertEqual(call_kwargs.kwargs["timeout"], 60.0)
        self.assertEqual(call_kwargs.kwargs["max_retries"], 1)

    def test_unknown_provider_raises(self):
        with self.assertRaises(ValueError):
            get_json_llm(provider="bad_provider")


class TestLlmTimeoutConfiguration(unittest.TestCase):
    def test_bad_timeout_values_fall_back_to_sixty_seconds(self):
        from core.connect import timeout_from_env

        for bad in ("", "60s", "0", "-5", "nan", "inf", "-inf"):
            with self.subTest(value=bad):
                self.assertEqual(timeout_from_env({"JENBINA_LLM_TIMEOUT_SECONDS": bad}), 60.0)
        self.assertEqual(timeout_from_env({"JENBINA_LLM_TIMEOUT_SECONDS": "30"}), 30.0)
        self.assertEqual(timeout_from_env({}), 60.0)
        with patch.dict(os.environ, {"JENBINA_LLM_TIMEOUT_SECONDS": "12.5"}):
            self.assertEqual(timeout_from_env(), 12.5)

    def test_bad_environment_timeout_does_not_break_module_loading(self):
        import core.connect as connect

        try:
            for bad in ("", "60s", "0", "-5", "nan", "inf"):
                with self.subTest(value=bad), \
                        patch.dict(os.environ, {"JENBINA_LLM_TIMEOUT_SECONDS": bad}):
                    importlib.reload(connect)
                    self.assertEqual(connect.LLM_TIMEOUT_SECONDS, 60.0)
        finally:
            importlib.reload(connect)

    def test_environment_timeout_reaches_every_provider_and_factory(self):
        import core.connect as connect
        try:
            with patch.dict(os.environ, {"JENBINA_LLM_TIMEOUT_SECONDS": "12.5"}):
                importlib.reload(connect)
                self.assertEqual(connect.LLM_TIMEOUT_SECONDS, 12.5)
                with patch("core.connect.ChatOpenAI") as chat:
                    for factory in (connect.get_llm, connect.get_json_llm):
                        for provider in ("openai", "openai-advanced"):
                            with self.subTest(factory=factory.__name__, provider=provider):
                                factory(provider=provider)
                                self.assertEqual(chat.call_args.kwargs["timeout"], 12.5)
                                self.assertEqual(chat.call_args.kwargs["max_retries"], 1)
        finally:
            importlib.reload(connect)


class TestGetRecommendedLlm(unittest.TestCase):
    """Tests for get_recommended_llm."""

    def test_recommended_configs_has_expected_keys(self):
        for key in ("development", "production", "meta_cognition"):
            self.assertIn(key, RECOMMENDED_CONFIGS)

    @patch("core.connect.get_llm")
    def test_development_use_case(self, mock_get_llm):
        mock_get_llm.return_value = MagicMock()
        get_recommended_llm(use_case="development", temperature=0)
        mock_get_llm.assert_called_once_with(provider="openai", temperature=0)

    @patch("core.connect.get_llm")
    def test_meta_cognition_use_case(self, mock_get_llm):
        mock_get_llm.return_value = MagicMock()
        get_recommended_llm(use_case="meta_cognition")
        mock_get_llm.assert_called_once_with(provider="openai-advanced", temperature=0)

    @patch("core.connect.get_llm")
    def test_unknown_use_case_defaults_to_openai(self, mock_get_llm):
        mock_get_llm.return_value = MagicMock()
        get_recommended_llm(use_case="nonexistent")
        mock_get_llm.assert_called_once_with(provider="openai", temperature=0)



class TestModelNames(unittest.TestCase):
    """The model names come from the environment, with defaults that exist."""

    def test_defaults(self):
        self.assertEqual(model_for("openai", {}), DEFAULT_FAST_MODEL)
        self.assertEqual(model_for("openai-advanced", {}), DEFAULT_ADVANCED_MODEL)
        self.assertNotEqual(DEFAULT_FAST_MODEL, "gpt-5-nano")   # retired by OpenAI: it answers 404

    def test_the_environment_names_the_models(self):
        env = {"JENBINA_FAST_MODEL": " small-one ", "JENBINA_ADVANCED_MODEL": "big-one"}
        self.assertEqual(model_for("openai", env), "small-one")
        self.assertEqual(model_for("openai-advanced", env), "big-one")
        self.assertEqual(model_for("openai", {"JENBINA_FAST_MODEL": "  "}), DEFAULT_FAST_MODEL)

    def test_an_unknown_provider_is_refused(self):
        with self.assertRaises(ValueError):
            model_for("someone-else", {})

    @patch("core.connect.ChatOpenAI")
    def test_both_factories_use_the_configured_names(self, mock_chat):
        with patch.dict(os.environ, {"JENBINA_FAST_MODEL": "small-one", "JENBINA_ADVANCED_MODEL": "big-one"}):
            get_llm(provider="openai")
            get_json_llm(provider="openai")
            get_llm(provider="openai-advanced")
            get_json_llm(provider="openai-advanced")
        self.assertEqual([c.kwargs["model"] for c in mock_chat.call_args_list],
                         ["small-one", "small-one", "big-one", "big-one"])

if __name__ == "__main__":
    unittest.main()
