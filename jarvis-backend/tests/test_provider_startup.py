"""Offline provider construction with fictional settings and no API calls."""

import os
import unittest
from unittest.mock import Mock, patch

from ai_routers import chatgpt_router, claude_router, multi_ai_router
from tts import elevenlabs_tts

SETTINGS = {
    "OPENAI_API_KEY": "fictional",
    "OPENAI_MODEL": "example",
    "ANTHROPIC_API_KEY": "fictional",
    "ANTHROPIC_MODEL": "example",
    "ELEVENLABS_API_KEY": "fictional",
    "AI_SELECTION_STRATEGY": "first",
}


@patch.dict(os.environ, SETTINGS, clear=True)
class ProviderStartupTests(unittest.TestCase):
    def test_client_initialization_failure_is_local_and_redacted(self):
        for module, name, router in [
            (chatgpt_router, "OpenAI", chatgpt_router.ChatGPTRouter),
            (claude_router, "Anthropic", claude_router.ClaudeRouter),
            (elevenlabs_tts, "ElevenLabs", elevenlabs_tts.ElevenLabsTTS),
        ]:
            with self.subTest(name=name), patch.object(
                module, name, side_effect=TypeError("fictional private detail")
            ), self.assertLogs(module.__name__, level="WARNING") as logs:
                provider = router()
                self.assertFalse(provider.available)
                self.assertIsNone(provider.client)
                self.assertNotIn("fictional private detail", str(logs.output))

    def test_missing_optional_sdk_does_not_take_down_voice_service(self):
        with patch.object(elevenlabs_tts, "ElevenLabs", None):
            self.assertFalse(elevenlabs_tts.ElevenLabsTTS().available)

    def test_fallback_still_uses_only_requested_providers(self):
        other = Mock()
        other.query.return_value = {"text": "Local fixture"}
        with patch.object(chatgpt_router, "OpenAI", side_effect=TypeError("failure")), \
                patch.object(multi_ai_router, "ClaudeRouter", return_value=other), \
                patch.object(multi_ai_router, "GrokRouter") as grok:
            router = multi_ai_router.MultiAIRouter()
            result = router.process_query("fixture", ["chatgpt", "claude"])
            self.assertEqual(result["provider"], "claude")
            grok.return_value.query.assert_not_called()

    @unittest.skipUnless(
        chatgpt_router.OpenAI and claude_router.Anthropic and elevenlabs_tts.ElevenLabs,
        "Install requirements.txt for the SDK compatibility check",
    )
    def test_installed_sdk_interfaces_without_network(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network attempted")):
            openai = chatgpt_router.ChatGPTRouter()
            claude = claude_router.ClaudeRouter()
            speech = elevenlabs_tts.ElevenLabsTTS()
            self.addCleanup(openai.client.close)
            self.addCleanup(claude.client.close)
            self.assertTrue(callable(openai.client.chat.completions.create))
            self.assertTrue(callable(claude.client.messages.create))
            self.assertTrue(callable(speech.client.generate))
