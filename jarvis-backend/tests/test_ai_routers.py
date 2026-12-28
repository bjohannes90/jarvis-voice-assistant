import os
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ai_routers import chatgpt_router, claude_router, grok_router, multi_ai_router


class ChatGPTRouterTests(unittest.TestCase):
    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key', 'OPENAI_MODEL': 'test-model'})
    @patch('ai_routers.chatgpt_router.OpenAI')
    def test_uses_supported_client_api(self, openai_client):
        client = openai_client.return_value
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content='Hello from Jarvis'))
            ],
            usage=SimpleNamespace(total_tokens=7),
        )

        router = chatgpt_router.ChatGPTRouter()
        result = router.query('hello')

        self.assertEqual(result['text'], 'Hello from Jarvis')
        self.assertEqual(result['tokens_used'], 7)
        client.chat.completions.create.assert_called_once()


class ClaudeRouterTests(unittest.TestCase):
    @patch.dict(
        os.environ,
        {'ANTHROPIC_API_KEY': 'test-key', 'ANTHROPIC_MODEL': 'test-model'},
    )
    @patch('ai_routers.claude_router.Anthropic')
    def test_reads_text_block_from_messages_response(self, anthropic_client):
        client = anthropic_client.return_value
        client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type='text', text='Hello from Claude')],
            usage=SimpleNamespace(input_tokens=2, output_tokens=3),
        )

        result = claude_router.ClaudeRouter().query('hello')

        self.assertEqual(result['text'], 'Hello from Claude')
        self.assertEqual(result['tokens_used'], 5)


class GrokRouterTests(unittest.TestCase):
    @patch.dict(
        os.environ,
        {'GROK_API_KEY': 'test-key', 'GROK_MODEL': 'test-model'},
    )
    @patch('ai_routers.grok_router.requests.post')
    def test_uses_xai_openai_compatible_endpoint(self, post):
        response = post.return_value
        response.json.return_value = {
            'choices': [{'message': {'content': 'Hello from Grok'}}],
            'usage': {'total_tokens': 4},
        }

        result = grok_router.GrokRouter().query('hello')

        self.assertEqual(result['text'], 'Hello from Grok')
        self.assertEqual(result['tokens_used'], 4)
        self.assertEqual(
            post.call_args.args[0],
            'https://api.x.ai/v1/chat/completions',
        )
        self.assertEqual(
            post.call_args.kwargs['headers']['Authorization'],
            'Bearer test-key',
        )


class MultiAIRouterTests(unittest.TestCase):
    def setUp(self):
        self.chatgpt = SimpleNamespace(query=lambda text: {'text': 'openai'})
        self.claude = SimpleNamespace(query=lambda text: {'text': 'anthropic'})
        self.grok = SimpleNamespace(query=lambda text: {'text': 'xai'})

    @patch.dict(os.environ, {'AI_SELECTION_STRATEGY': 'best'})
    @patch('ai_routers.multi_ai_router.GrokRouter')
    @patch('ai_routers.multi_ai_router.ClaudeRouter')
    @patch('ai_routers.multi_ai_router.ChatGPTRouter')
    def test_best_is_provider_priority_not_a_quality_score(
        self, chatgpt_router, claude_router, grok_router
    ):
        chatgpt_router.return_value = self.chatgpt
        claude_router.return_value = self.claude
        grok_router.return_value = self.grok

        result = multi_ai_router.MultiAIRouter().process_query(
            'hello', ['claude', 'chatgpt']
        )

        self.assertEqual(result['provider'], 'claude')
        self.assertEqual(result['text'], 'anthropic')
        self.assertEqual(result['selection_strategy'], 'priority')

    @patch.dict(os.environ, {'AI_SELECTION_STRATEGY': 'first'})
    @patch('ai_routers.multi_ai_router.GrokRouter')
    @patch('ai_routers.multi_ai_router.ClaudeRouter')
    @patch('ai_routers.multi_ai_router.ChatGPTRouter')
    def test_first_falls_back_in_requested_order(
        self, chatgpt_router, claude_router, grok_router
    ):
        def fail(_text):
            raise RuntimeError('provider unavailable')

        self.chatgpt.query = fail
        chatgpt_router.return_value = self.chatgpt
        claude_router.return_value = self.claude
        grok_router.return_value = self.grok

        result = multi_ai_router.MultiAIRouter().process_query(
            'hello', ['chatgpt', 'claude']
        )

        self.assertEqual(result['provider'], 'claude')
        self.assertEqual(result['provider_errors'], {'chatgpt': 'RuntimeError'})

    def test_rejects_unknown_provider_before_dispatch(self):
        with patch.dict(os.environ, {'AI_SELECTION_STRATEGY': 'best'}):
            with patch('ai_routers.multi_ai_router.ChatGPTRouter', return_value=self.chatgpt), \
                    patch('ai_routers.multi_ai_router.ClaudeRouter', return_value=self.claude), \
                    patch('ai_routers.multi_ai_router.GrokRouter', return_value=self.grok):
                router = multi_ai_router.MultiAIRouter()

        with self.assertRaisesRegex(ValueError, 'unknown AI provider'):
            router.process_query('hello', ['unconfigured'])

    @patch.dict(os.environ, {'AI_SELECTION_STRATEGY': 'all'})
    @patch('ai_routers.multi_ai_router.GrokRouter')
    @patch('ai_routers.multi_ai_router.ClaudeRouter')
    @patch('ai_routers.multi_ai_router.ChatGPTRouter')
    def test_all_queries_selected_providers_concurrently(
        self, chatgpt_router, claude_router, grok_router
    ):
        barrier = threading.Barrier(2)

        def response(text):
            barrier.wait(timeout=2)
            return {'text': text}

        self.chatgpt.query = lambda _text: response('openai')
        self.claude.query = lambda _text: response('anthropic')
        chatgpt_router.return_value = self.chatgpt
        claude_router.return_value = self.claude
        grok_router.return_value = self.grok

        result = multi_ai_router.MultiAIRouter().process_query(
            'hello', ['chatgpt', 'claude']
        )

        self.assertEqual(result['providers_used'], ['chatgpt', 'claude'])
        self.assertIn('chatgpt: openai', result['text'])
        self.assertIn('claude: anthropic', result['text'])


if __name__ == '__main__':
    unittest.main()
