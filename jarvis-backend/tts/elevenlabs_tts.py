"""ElevenLabs TTS Implementation."""

import logging
import os
import base64
from typing import Optional

try:
    from elevenlabs import client, VoiceSettings
    from elevenlabs.client import ElevenLabs
except ImportError:
    ElevenLabs = None

logger = logging.getLogger(__name__)


class ElevenLabsTTS:
    """ElevenLabs text-to-speech provider."""

    def __init__(self):
        """Initialize ElevenLabs client."""
        self.api_key = os.getenv('ELEVENLABS_API_KEY')
        self.voice_id = os.getenv('ELEVENLABS_VOICE_ID', 'JZ1eUVCV5j7hNrk26TSt')
        self.model = os.getenv('ELEVENLABS_MODEL', 'eleven_monolingual_v1')
        
        if not self.api_key:
            logger.warning("ElevenLabs API key not configured")
            self.available = False
        else:
            self.available = True
            self.client = ElevenLabs(api_key=self.api_key)

    def synthesize(self, text: str, language: str = 'en-US') -> str:
        """Synthesize text using ElevenLabs.
        
        Args:
            text: Text to synthesize
            language: Language code (for future use)
        
        Returns:
            Base64 encoded audio data
        """
        if not self.available:
            raise Exception("ElevenLabs not configured")
        
        try:
            # Generate speech
            audio = self.client.generate(
                text=text,
                voice=self.voice_id,
                model=self.model,
                voice_settings=VoiceSettings(
                    stability=0.5,
                    similarity_boost=0.9
                )
            )
            
            # Convert to base64
            audio_bytes = b''.join(audio)
            audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
            
            return f"data:audio/mp3;base64,{audio_b64}"
        
        except Exception as e:
            logger.error(f"ElevenLabs synthesis failed: {str(e)}")
            raise
