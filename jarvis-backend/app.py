"""Main Jarvis Assistant Backend Application."""

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import logging
import os
from datetime import datetime

from ai_routers.multi_ai_router import MultiAIRouter
from tts.jarvis_voice import JarvisVoice
from models.request import QueryRequest
from utils.logger import setup_logger

# Load environment variables
load_dotenv()

# Setup logging
logger = setup_logger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize AI router and TTS
ai_router = MultiAIRouter()
tts_manager = JarvisVoice()


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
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
    try:
        data = request.get_json()
        
        # Validate request
        if not data or 'text' not in data:
            return jsonify({'error': 'Missing required field: text'}), 400
        
        # Parse request
        query_req = QueryRequest(
            text=data.get('text'),
            user_id=data.get('user_id', 'unknown'),
            device=data.get('device', 'unknown'),
            ai_providers=data.get('ai_providers', ['chatgpt', 'claude']),
            include_audio=data.get('include_audio', True),
            language=data.get('language', 'en-US')
        )
        
        logger.info(f"Processing query from {query_req.device}: {query_req.text}")
        
        # Get AI response
        ai_response = ai_router.process_query(
            text=query_req.text,
            providers=query_req.ai_providers,
            user_id=query_req.user_id
        )
        
        response_data = {
            'response': ai_response['text'],
            'provider': ai_response['provider'],
            'confidence': ai_response['confidence'],
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Generate audio if requested
        if query_req.include_audio:
            audio_url = tts_manager.synthesize(
                text=ai_response['text'],
                language=query_req.language
            )
            response_data['audio_url'] = audio_url
        
        logger.info(f"Response generated: {ai_response['provider']} (confidence: {ai_response['confidence']})")
        
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/query-audio', methods=['POST'])
def query_audio():
    """Query with audio input (for voice devices).
    
    Expected multipart/form-data:
    - audio: Binary audio file (wav, mp3)
    - device: Device identifier
    """
    try:
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        device = request.form.get('device', 'unknown')
        
        # TODO: Implement speech-to-text
        # For now, return placeholder
        return jsonify({
            'error': 'Audio processing not yet implemented',
            'message': 'Please use the /api/query endpoint with text'
        }), 501
        
    except Exception as e:
        logger.error(f"Error processing audio query: {str(e)}")
        return jsonify({'error': str(e)}), 500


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
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({'error': 'Missing required field: text'}), 400
        
        text = data.get('text')
        provider = data.get('provider', 'elevenlabs')
        language = data.get('language', 'en-US')
        
        audio_url = tts_manager.synthesize(
            text=text,
            provider=provider,
            language=language
        )
        
        return jsonify({
            'audio_url': audio_url,
            'provider': provider,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error generating TTS: {str(e)}")
        return jsonify({'error': str(e)}), 500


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
                'display_name': 'OpenAI GPT-4',
                'available': os.getenv('OPENAI_API_KEY') is not None
            },
            {
                'name': 'claude',
                'display_name': 'Anthropic Claude',
                'available': os.getenv('ANTHROPIC_API_KEY') is not None
            },
            {
                'name': 'grok',
                'display_name': 'xAI Grok',
                'available': os.getenv('GROK_API_KEY') is not None
            }
        ]
    }), 200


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
