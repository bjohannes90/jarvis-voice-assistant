"""ChatGPT (OpenAI) Router."""

import logging
import os
from typing import Dict, Any

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

logger = logging.getLogger(__name__)


class ChatGPTRouter:
    """Route queries to OpenAI ChatGPT."""

    def __init__(self):
        """Initialize ChatGPT router."""
        self.api_key = os.getenv('OPENAI_API_KEY', '').strip()
        self.model = os.getenv('OPENAI_MODEL', '').strip()
        self.available = False
        self.client = None
        if not self.api_key or not self.model or OpenAI is None:
            logger.warning("OpenAI provider requires API key, model, and SDK")
            return

        try:
            self.client = OpenAI(api_key=self.api_key)
        except Exception as exc:
            # Keep unrelated providers available. SDK errors can include secrets.
            logger.warning("OpenAI client unavailable (%s)", type(exc).__name__)
            return
        self.available = True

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
            response = self.client.chat.completions.create(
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
            
            message = response.choices[0].message.content
            if not message:
                raise ValueError("OpenAI returned an empty response")
            
            return {
                'text': message,
                'model': self.model,
                'tokens_used': response.usage.total_tokens if response.usage else 0
            }
        
        except Exception as e:
            logger.exception("ChatGPT query failed")
            raise
