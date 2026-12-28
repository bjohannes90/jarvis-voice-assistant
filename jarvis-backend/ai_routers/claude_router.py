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
        self.api_key = os.getenv('ANTHROPIC_API_KEY', '').strip()
        self.model = os.getenv('ANTHROPIC_MODEL', '').strip()
        self.available = False
        self.client = None
        if not self.api_key or not self.model or Anthropic is None:
            logger.warning("Anthropic provider requires API key, model, and SDK")
            return

        try:
            self.client = Anthropic(api_key=self.api_key)
        except Exception as exc:
            # Keep unrelated providers available. SDK errors can include secrets.
            logger.warning("Anthropic client unavailable (%s)", type(exc).__name__)
            return
        self.available = True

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
            
            response_text = next(
                (block.text for block in message.content if getattr(block, 'type', None) == 'text'),
                None,
            )
            if not response_text:
                raise ValueError("Anthropic returned no text content")
            
            return {
                'text': response_text,
                'model': self.model,
                'tokens_used': message.usage.input_tokens + message.usage.output_tokens
            }
        
        except Exception as e:
            logger.exception("Claude query failed")
            raise
