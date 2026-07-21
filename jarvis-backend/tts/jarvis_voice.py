"""Jarvis Voice TTS Manager."""

import logging
import os
from typing import Optional
from .elevenlabs_tts import ElevenLabsTTS
from .azure_tts import AzureTTS
from .google_tts import GoogleTTS

logger = logging.getLogger(__name__)


class JarvisVoice:
    """Manager for Jarvis voice synthesis."""

    def __init__(self):
        """Initialize TTS providers."""
        self.default_provider = os.getenv('TTS_PROVIDER', 'elevenlabs')
        self.providers = {
            'elevenlabs': ElevenLabsTTS(),
            'azure': AzureTTS(),
            'google': GoogleTTS()
        }

    def synthesize(self, text: str, provider: Optional[str] = None, language: str = 'en-US') -> str:
        """Synthesize text to speech.
        
        Args:
            text: Text to synthesize
            provider: TTS provider (default: elevenlabs)
            language: Language code
        
        Returns:
            URL to audio file or base64 encoded audio
        """
        provider_name = provider or self.default_provider
        
        if provider_name not in self.providers:
            logger.warning(f"Unknown provider: {provider_name}, using default")
            provider_name = self.default_provider
        
        try:
            provider_instance = self.providers[provider_name]
            return provider_instance.synthesize(text, language)
        except Exception as e:
            logger.error(f"TTS synthesis failed: {str(e)}")
            # Fall back to another provider
            for fallback_provider in ['elevenlabs', 'azure', 'google']:
                if fallback_provider != provider_name:
                    try:
                        return self.providers[fallback_provider].synthesize(text, language)
                    except:
                        continue
            raise
