"""Azure Speech Services TTS Implementation."""

import logging
import os
import base64
from typing import Optional

try:
    import azure.cognitiveservices.speech as speechsdk
except ImportError:
    speechsdk = None

logger = logging.getLogger(__name__)


class AzureTTS:
    """Azure Speech Services text-to-speech provider."""

    def __init__(self):
        """Initialize Azure Speech Services."""
        self.api_key = os.getenv('AZURE_SPEECH_KEY')
        self.region = os.getenv('AZURE_SPEECH_REGION', 'eastus')
        self.voice_name = os.getenv('AZURE_VOICE_NAME', 'en-US-AriaNeural')
        
        if not self.api_key or speechsdk is None:
            logger.warning("Azure Speech Services not configured")
            self.available = False
        else:
            self.available = True

    def synthesize(self, text: str, language: str = 'en-US') -> str:
        """Synthesize text using Azure Speech Services.
        
        Args:
            text: Text to synthesize
            language: Language code
        
        Returns:
            Base64 encoded audio data
        """
        if not self.available:
            raise Exception("Azure Speech Services not configured")
        
        try:
            speech_config = speechsdk.SpeechConfig(
                subscription=self.api_key,
                region=self.region
            )
            
            # Use the configured voice
            speech_config.speech_synthesis_voice_name = self.voice_name
            
            # Synthesize to memory
            audio_config = speechsdk.audio.AudioOutputConfig(use_default_speaker=False)
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=speech_config,
                audio_config=audio_config
            )
            
            result = synthesizer.speak_text_async(text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                audio_b64 = base64.b64encode(result.audio_data).decode('utf-8')
                return f"data:audio/wav;base64,{audio_b64}"
            else:
                raise Exception(f"Azure TTS failed: {result.reason}")
        
        except Exception as e:
            logger.warning("Speech synthesis failed (%s)", type(e).__name__)
            raise
