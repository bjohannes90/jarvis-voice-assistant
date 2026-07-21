"""Google Cloud Speech Services TTS Implementation."""

import logging
import os
import base64
from typing import Optional

try:
    from google.cloud import texttospeech
except ImportError:
    texttospeech = None

logger = logging.getLogger(__name__)


class GoogleTTS:
    """Google Cloud Text-to-Speech provider."""

    def __init__(self):
        """Initialize Google Cloud TTS."""
        self.credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
        
        if not self.credentials_path or not os.path.exists(self.credentials_path):
            logger.warning("Google Cloud credentials not configured")
            self.available = False
        else:
            self.available = True
            self.client = texttospeech.TextToSpeechClient()

    def synthesize(self, text: str, language: str = 'en-US') -> str:
        """Synthesize text using Google Cloud TTS.
        
        Args:
            text: Text to synthesize
            language: Language code
        
        Returns:
            Base64 encoded audio data
        """
        if not self.available:
            raise Exception("Google Cloud TTS not configured")
        
        try:
            synthesis_input = texttospeech.SynthesisInput(text=text)
            
            voice = texttospeech.VoiceSelectionParams(
                language_code="en-GB",  # British English for Jarvis
                name="en-GB-Neural2-C"  # Premium British male voice
            )
            
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3
            )
            
            response = self.client.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )
            
            audio_b64 = base64.b64encode(response.audio_content).decode('utf-8')
            return f"data:audio/mp3;base64,{audio_b64}"
        
        except Exception as e:
            logger.error(f"Google TTS synthesis failed: {str(e)}")
            raise
