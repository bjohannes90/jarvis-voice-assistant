"""ChatGPT (OpenAI) Router."""

import logging
import os
from typing import Dict, Any

try:
    import openai
except ImportError:
    openai = None

logger = logging.getLogger(__name__)


class ChatGPTRouter:
    """Route queries to OpenAI ChatGPT."""

    def __init__(self):
        """Initialize ChatGPT router."""
        self.api_key = os.getenv('OPENAI_API_KEY')
        self.model = os.getenv('OPENAI_MODEL', 'gpt-4-turbo')
        
        if not self.api_key:
            logger.warning("OpenAI API key not configured")
            self.available = False
        else:
            self.available = True
            openai.api_key = self.api_key

    def query(self, text: str) -> Dict[str, Any]:
        """Query ChatGPT.
        
        Args:
            text: User query
        
        Returns:
            Dict with response and metadata
        """
        if not self.available:
            raise Exception("OpenAI API not configured")
        
        try:
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Jarvis, an intelligent assistant with a British accent. Be concise, professional, and helpful. Respond as if you're speaking in a sophisticated manner."
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            message = response['choices'][0]['message']['content']
            
            return {
                'text': message,
                'confidence': 0.95,
                'quality_score': 0.9,
                'model': self.model,
                'tokens_used': response['usage']['total_tokens']
            }
        
        except Exception as e:
            logger.error(f"ChatGPT query failed: {str(e)}")
            raise
