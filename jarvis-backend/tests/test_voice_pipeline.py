"""Fictional audio, local HA HTTP peer, no cloud accounts and no physical devices."""
import io
import os
import threading
import unittest
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import Mock, patch

import app
from connectors.home_assistant_connector import HomeAssistantConnector

AUTH = {'X-API-Key': 'test-key'}


def wav(rate=16000, n=4800):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as output:
        output.setparams((1, 2, rate, 0, 'NONE', ''))
        output.writeframes(bytes(n * 2))
    return buf.getvalue()


@patch.dict(os.environ, {'API_KEY': 'test-key'}, clear=True)
class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def audio(self, body=None, **options):
        return self.client.post('/api/query-audio', headers=AUTH, data={
            'audio': (io.BytesIO(wav() if body is None else body), 'fiction.wav'), **options
        })

    def test_unauthorized_cannot_probe_or_transcribe(self):
        with patch.object(app.ha_connector, 'probe') as probe, patch('app.local_voice.recognize') as stt:
            self.assertEqual(self.client.get('/api/readiness').status_code, 401)
            self.assertEqual(self.client.post('/api/query-audio').status_code, 401)
            probe.assert_not_called()
            stt.assert_not_called()

    def test_ha_check_only_contacts_api_root(self):
        seen = []
        class Peer(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                seen.append((self.command, self.path, self.headers.get('Authorization')))
                self.send_response(self.server.status)
                if self.server.status == 302:
                    self.send_header('Location', '/must-not-follow')
                self.end_headers()
                self.wfile.write(b'{"message":"API running."}')

        with ThreadingHTTPServer(('127.0.0.1', 0), Peer) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                ha = HomeAssistantConnector()
                ha.ha_url = 'http://127.0.0.1:%d' % server.server_port
                with patch.object(app, 'ha_connector', ha):
                    self.assertEqual(self.client.get('/api/readiness', headers=AUTH).json['home_assistant'],
                                     'unconfigured')
                    self.assertFalse(seen)
                    ha.ha_token = 'fake-credential'
                    for code, expected in [(200, 'reachable'), (401, 'access_denied'), (302, 'unavailable')]:
                        server.status = code
                        result = self.client.get('/api/readiness', headers=AUTH)
                        self.assertEqual(result.json['home_assistant'], expected)
                        self.assertEqual(result.headers['Cache-Control'], 'no-store')
                        self.assertNotIn(b'fake-credential', result.data)
                self.assertEqual(seen, [('GET', '/api/', 'Bearer fake-credential')] * 3)
            finally:
                server.shutdown()

    def test_reject_malformed_and_excessive_input_before_decoding(self):
        with patch('app.local_voice.recognize') as decode:
            for body in (b'bad', wav(8000), wav()[:-4], wav(n=240001)):
                self.assertEqual(self.audio(body).status_code, 400)
            self.assertEqual(self.audio(bytes(510000)).status_code, 413)
            self.assertEqual(self.audio(mode=['transcribe', 'query']).status_code, 400)
            self.assertEqual(self.audio(include_audio='true').status_code, 400)
            self.assertEqual(self.audio(mode='execute').status_code, 400)
            decode.assert_not_called()

    def test_real_recognizer_silence(self):
        with patch('socket.socket.connect', side_effect=AssertionError('network')):
            self.assertEqual(self.audio().status_code, 422)

    def test_default_is_private_even_if_transcript_looks_like_a_command(self):
        with patch('app.local_voice.recognize', return_value='unlock the house'), \
                patch.object(app, 'ai_router') as ai, patch.object(app, 'ha_connector') as ha, \
                patch.object(app, 'tts_manager') as voice:
            result = self.audio()
            self.assertEqual(result.json['transcript'], 'unlock the house')
            self.assertEqual(result.headers['Cache-Control'], 'no-store')
            self.assertFalse(ai.mock_calls or ha.mock_calls or voice.mock_calls)

    def test_explicit_voice_question_keeps_answer_on_tts_failure(self):
        with patch('app.local_voice.recognize', return_value='test question'), \
                patch.object(app.ai_router.providers['chatgpt'], 'query', return_value={'text': 'sample'}) as ai, \
                patch.object(app.tts_manager, 'synthesize', side_effect=Exception('private-token')) as voice:
            result = self.audio(mode='query', include_audio='true')
            self.assertEqual(result.json['response'], 'sample')
            self.assertIn('audio_error', result.json)
            self.assertNotIn(b'private-token', result.data)
            ai.assert_called_once_with('test question')
            voice.assert_called_once()

    def test_speech_failure_never_forwards_to_another_provider(self):
        first, other = Mock(), Mock()
        first.synthesize.side_effect = Exception('private-token')
        with patch.object(app.tts_manager, 'providers', {'azure': first, 'google': other}), \
                patch.object(app.tts_manager, 'default_provider', 'azure'):
            result = self.client.post('/api/tts', headers=AUTH, json={'text': 'fiction'})
            self.assertEqual(result.status_code, 502)
            self.assertNotIn(b'private-token', result.data)
            self.assertEqual(self.client.post('/api/tts', headers=AUTH,
                                              json={'text': 'x', 'provider': 'typo'}).status_code, 400)
            first.synthesize.assert_called_once()
            other.synthesize.assert_not_called()
