"""Grok (xAI) Router."""

import logging
import os
from typing import Dict, Any
import requests

logger = logging.getLogger(__name__)


class GrokRouter:
    """Route queries to xAI Grok."""

    def __init__(self):
        """Initialize Grok router."""
        self.api_key = os.getenv('GROK_API_KEY')
        self.model = os.getenv('GROK_MODEL', 'grok-2')
        self.api_url = "https://api.x.ai/openai/v1"
        
        if not self.api_key:
            logger.warning("Grok API key not configured")
            self.available = False
        else:
            self.available = True

    def query(self, text: str) -> Dict[str, Any]:
        """Query Grok.
        
        Args:
            text: User query
        
        Returns:
            Dict with response and metadata
        """
        if not self.available:
            raise Exception("Grok API not configured")
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are Jarvis, an intelligent assistant with a British accent. Be concise, professional, and helpful. Respond as if you're speaking in a sophisticated manner."
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 500
            }
            
            response = requests.post(
                f"{self.api_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            response.raise_for_status()
            data = response.json()
            
            message = data['choices'][0]['message']['content']
            
            return {
                'text': message,
                'confidence': 0.90,
                'quality_score': 0.88,
                'model': self.model,
                'tokens_used': data.get('usage', {}).get('total_tokens', 0)
            }
        
        except Exception as e:
            logger.error(f"Grok query failed: {str(e)}")
            raise
