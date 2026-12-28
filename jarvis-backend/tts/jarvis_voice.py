"""Jarvis Voice TTS Manager."""

import os
from typing import Optional
from .elevenlabs_tts import ElevenLabsTTS
from .azure_tts import AzureTTS
from .google_tts import GoogleTTS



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
        name = self.default_provider if provider is None else provider
        if not isinstance(name, str) or name not in self.providers:
            raise ValueError("Unknown TTS provider")
        # Never resend private text to a different provider on failure.
        return self.providers[name].synthesize(text, language)
