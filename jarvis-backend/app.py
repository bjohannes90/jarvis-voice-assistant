"""Main Jarvis Assistant Backend Application."""

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import logging
import os
import hmac
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge
import local_voice
from datetime import datetime, timezone

from ai_routers.multi_ai_router import MultiAIRouter
from connectors.home_assistant_connector import HomeAssistantConnector
from tts.jarvis_voice import JarvisVoice
from models.request import QueryRequest
from utils.logger import setup_logger

# Load environment variables
load_dotenv()

# Setup logging
logger = setup_logger(__name__)

# Initialize Flask app
app = Flask(__name__)
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        'CORS_ORIGINS', 'http://homeassistant.local:8123'
    ).split(',')
    if origin.strip()
]
CORS(
    app,
    origins=cors_origins,
    allow_headers=['Content-Type', 'X-API-Key', 'X-Jarvis-Confirmation'],
)

# Initialize AI router and TTS
ai_router = MultiAIRouter()
tts_manager = JarvisVoice()
ha_connector = HomeAssistantConnector()


@app.before_request
def require_api_key():
    """Require a configured API key for every API route."""
    if request.method == 'OPTIONS':
        return None
    if not request.path.startswith('/api/'):
        return None

    expected_key = os.getenv('API_KEY', '')
    if not expected_key:
        return jsonify({'error': 'API authentication is not configured'}), 503

    supplied_key = request.headers.get('X-API-Key', '')
    if not hmac.compare_digest(
        supplied_key.encode('utf-8'), expected_key.encode('utf-8')
    ):
        return jsonify({'error': 'Unauthorized'}), 401
    return None


@app.after_request
def private_response(response):
    if request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/api/readiness')
def readiness():
    """Probe only the HA API root. Provider flags are configuration, never billing checks."""
    return jsonify({
        'home_assistant': ha_connector.probe(),
        'allowed_reads': len(ha_connector.read_allowlist),
        'local_transcription': 'pocketsphinx-en-US',
        'ai_configured': [k for k, v in ai_router.providers.items() if v.available],
        'tts_configured': [k for k, v in tts_manager.providers.items() if v.available],
        'tts_default_configured': bool(getattr(
            tts_manager.providers.get(tts_manager.default_provider), 'available', False)),
    })


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'service': 'Jarvis Voice Assistant Backend'
    }), 200


@app.route('/api/query', methods=['POST'])
def query():
    """Main query endpoint.
    
    Expected JSON:
    {
        "text": "What's the weather?",
        "user_id": "user_123",
        "device": "nest_hub_max",
        "ai_providers": ["chatgpt", "claude", "grok"],
        "include_audio": true
    }
    """
    return _answer(request.get_json(silent=True))


def _answer(data):
    try:
        # Validate request
        if not isinstance(data, dict) or 'text' not in data:
            return jsonify({'error': 'Missing required field: text'}), 400
        if not isinstance(data['text'], str) or not data['text'].strip():
            return jsonify({'error': 'text must be a non-empty string'}), 400
        if 'include_audio' in data and not isinstance(data['include_audio'], bool):
            return jsonify({'error': 'include_audio must be a boolean'}), 400
        
        # Parse request
        default_providers = [
            provider.strip()
            for provider in os.getenv('AI_DEFAULT_PROVIDERS', 'chatgpt').split(',')
            if provider.strip()
        ]
        query_req = QueryRequest(
            text=data['text'].strip(),
            user_id=data.get('user_id', 'unknown'),
            device=data.get('device', 'unknown'),
            ai_providers=data.get('ai_providers', default_providers),
            include_audio=data.get('include_audio', False),
            language=data.get('language', 'en-US')
        )
        if not isinstance(query_req.ai_providers, list) or not all(
            isinstance(provider, str) for provider in query_req.ai_providers
        ):
            return jsonify({'error': 'ai_providers must be a list of provider names'}), 400

        logger.info("Processing query")
        
        # Get AI response
        ai_response = ai_router.process_query(
            text=query_req.text,
            providers=query_req.ai_providers,
            user_id=query_req.user_id
        )
        
        response_data = {
            'response': ai_response['text'],
            'provider': ai_response['provider'],
            'providers_used': ai_response['providers_used'],
            'selection_strategy': ai_response['selection_strategy'],
            'provider_errors': ai_response['provider_errors'],
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        if 'provider_responses' in ai_response:
            response_data['provider_responses'] = ai_response['provider_responses']
        
        # Generate audio if requested
        if query_req.include_audio:
            try:
                response_data['audio_url'] = tts_manager.synthesize(
                    text=ai_response['text'], language=query_req.language
                )
            except Exception:
                response_data['audio_error'] = 'Speech unavailable. Text response retained.'
        
        logger.info(
            "Response generated by provider(s): %s",
            ', '.join(ai_response['providers_used']),
        )
        
        return jsonify(response_data), 200
        
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except RuntimeError as exc:
        logger.warning("AI query failed: %s", exc)
        return jsonify({'error': 'Selected AI providers are unavailable'}), 502
    except Exception:
        logger.error("Error processing query")
        return jsonify({'error': 'Unable to process query'}), 500


@app.route('/api/query-audio', methods=['POST'])
def query_audio():
    """Transcribe locally. Only an explicit query mode forwards text to the default AI."""
    request.max_content_length = 500_000  # 15 s of PCM plus bounded multipart headers
    request.max_form_parts = 3
    try:
        if list(request.files) != ['audio'] or len(request.files.getlist('audio')) != 1:
            return jsonify(error='Send one WAV in the audio field'), 400
        if set(request.form) - {'mode', 'include_audio'} or any(
            len(request.form.getlist(k)) != 1 for k in request.form
        ):
            return jsonify(error='Unexpected or repeated option'), 400
        mode = request.form.get('mode', 'transcribe')
        speech = request.form.get('include_audio', 'false')
        if mode not in ('transcribe', 'query') or speech not in ('true', 'false'):
            return jsonify(error='Invalid audio options'), 400
        if mode != 'query' and speech != 'false':
            return jsonify(error='Speech output requires explicit query mode'), 400
        pcm = local_voice.pcm_frames(request.files['audio'].read())
    except RequestEntityTooLarge:
        return jsonify(error='Recording too large'), 413
    except (BadRequest, ValueError):
        return jsonify(error='Use 16 kHz mono 16-bit PCM WAV up to 15 seconds'), 400
    try:
        transcript = local_voice.recognize(pcm)
    except Exception:
        return jsonify(error='Local transcription unavailable'), 503
    if not transcript:
        return jsonify(error='No speech recognized'), 422
    if mode == 'transcribe':
        return jsonify(transcript=transcript, provider='pocketsphinx')
    return _answer({'text': transcript, 'include_audio': speech == 'true'})


@app.route('/api/tts', methods=['POST'])
def text_to_speech():
    """Generate TTS audio from text.
    
    Expected JSON:
    {
        "text": "Hello, this is Jarvis",
        "provider": "elevenlabs",
        "language": "en-US"
    }
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('text'), str) or not data['text'].strip():
        return jsonify(error='Provide nonempty text'), 400
    provider = data.get('provider', tts_manager.default_provider)
    if not isinstance(provider, str) or provider not in tts_manager.providers:
        return jsonify(error='Unknown TTS provider'), 400
    try:
        audio = tts_manager.synthesize(data['text'], provider, data.get('language', 'en-US'))
        return jsonify(audio_url=audio, provider=provider,
                       timestamp=datetime.now(timezone.utc).isoformat())
    except Exception:
        return jsonify(error='Selected speech provider unavailable'), 502


@app.route('/api/voice-options', methods=['GET'])
def voice_options():
    """Get available voice options."""
    return jsonify({
        'voices': [
            {
                'id': 'JZ1eUVCV5j7hNrk26TSt',
                'name': 'Jarvis (Default)',
                'provider': 'elevenlabs',
                'accent': 'British',
                'description': 'Sophisticated British accent, Jarvis-style'
            },
            {
                'id': 'EXAVITQu4vr4xnSDxMaL',
                'name': 'Serena',
                'provider': 'elevenlabs',
                'accent': 'British',
                'description': 'Female British accent'
            }
        ]
    }), 200


@app.route('/api/ai-providers', methods=['GET'])
def ai_providers():
    """Get available AI providers."""
    return jsonify({
        'providers': [
            {
                'name': 'chatgpt',
                'display_name': 'OpenAI',
                'available': ai_router.providers['chatgpt'].available
            },
            {
                'name': 'claude',
                'display_name': 'Anthropic Claude',
                'available': ai_router.providers['claude'].available
            },
            {
                'name': 'grok',
                'display_name': 'xAI Grok',
                'available': ai_router.providers['grok'].available
            }
        ]
    }), 200


@app.route('/api/ha-entities', methods=['GET'])
def ha_entities():
    """Read only Home Assistant entities explicitly allowlisted in configuration."""
    try:
        entities = ha_connector.get_all_entities()
        return jsonify({
            'entities': entities,
            'total': sum(len(items) for items in entities.values()),
        }), 200
    except RuntimeError as exc:
        return jsonify({'error': str(exc)}), 503
    except Exception:
        logger.exception("Home Assistant allowlisted entity read failed")
        return jsonify({'error': 'Home Assistant read failed'}), 502


@app.route('/api/ha/scripts/<script_name>', methods=['POST'])
def run_ha_script(script_name):
    """Run a fixed guarded script, never an arbitrary Home Assistant service."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) - {'inputs'}:
        return jsonify({'error': 'Only the inputs object is accepted'}), 400

    try:
        result = ha_connector.request_guarded_script(
            script_name=script_name,
            inputs=data.get('inputs', {}),
        )
        return jsonify(result), 202
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except PermissionError as exc:
        return jsonify({'error': str(exc)}), 403
    except RuntimeError as exc:
        return jsonify({'error': str(exc)}), 503
    except Exception:
        logger.exception("Guarded Home Assistant script failed")
        return jsonify({'error': 'Home Assistant script request failed'}), 502


@app.route('/api/ha/confirmations/<confirmation_id>', methods=['POST'])
def confirm_ha_script(confirmation_id):
    """Execute a pending high-consequence script after explicit user confirmation."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {'confirmation_phrase'}:
        return jsonify({'error': 'confirmation_phrase is required'}), 400
    phrase = data['confirmation_phrase']
    if not isinstance(phrase, str):
        return jsonify({'error': 'confirmation_phrase must be a string'}), 400

    try:
        result = ha_connector.confirm_guarded_script(
            confirmation_id=confirmation_id,
            confirmation_phrase=phrase,
            confirmation_key=request.headers.get('X-Jarvis-Confirmation', ''),
        )
        return jsonify(result), 202
    except TimeoutError as exc:
        return jsonify({'error': str(exc)}), 410
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except PermissionError as exc:
        return jsonify({'error': str(exc)}), 403
    except RuntimeError as exc:
        return jsonify({'error': str(exc)}), 503
    except Exception:
        logger.exception("Confirmed Home Assistant script failed")
        return jsonify({'error': 'Home Assistant script request failed'}), 502


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    port = int(os.getenv('BACKEND_PORT', 5000))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'
    
    logger.info(f"Starting Jarvis Assistant Backend on port {port}")
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug
    )
