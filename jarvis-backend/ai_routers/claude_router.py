"""Claude (Anthropic) Router."""

import logging
import os
from typing import Dict, Any

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

logger = logging.getLogger(__name__)


class ClaudeRouter:
    """Route queries to Anthropic Claude."""

    def __init__(self):
        """Initialize Claude router."""
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        self.model = os.getenv('ANTHROPIC_MODEL', 'claude-3-opus-20240229')
        
        if not self.api_key:
            logger.warning("Anthropic API key not configured")
            self.available = False
        else:
            self.available = True
            self.client = Anthropic(api_key=self.api_key)

    def query(self, text: str) -> Dict[str, Any]:
        """Query Claude.
        
        Args:
            text: User query
        
        Returns:
            Dict with response and metadata
        """
        if not self.available:
            raise Exception("Anthropic API not configured")
        
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                system="You are Jarvis, an intelligent assistant with a British accent. Be concise, professional, and helpful. Respond as if you're speaking in a sophisticated manner.",
                messages=[
                    {
                        "role": "user",
                        "content": text
                    }
                ]
            )
            
            response_text = message.content[0].text
            
            return {
                'text': response_text,
                'confidence': 0.95,
                'quality_score': 0.92,
                'model': self.model,
                'tokens_used': message.usage.input_tokens + message.usage.output_tokens
            }
        
        except Exception as e:
            logger.error(f"Claude query failed: {str(e)}")
            raise
