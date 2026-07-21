"""Multi-AI Router that aggregates responses from multiple AI providers."""

import asyncio
import logging
import os
from typing import Dict, List, Any
from concurrent.futures import ThreadPoolExecutor

from .chatgpt_router import ChatGPTRouter
from .claude_router import ClaudeRouter
from .grok_router import GrokRouter

logger = logging.getLogger(__name__)


class MultiAIRouter:
    """Routes queries to multiple AI providers and selects best response."""

    def __init__(self):
        """Initialize AI routers."""
        self.chatgpt = ChatGPTRouter()
        self.claude = ClaudeRouter()
        self.grok = GrokRouter()
        self.selection_strategy = os.getenv('AI_SELECTION_STRATEGY', 'best')
        self.executor = ThreadPoolExecutor(max_workers=3)

    def process_query(self, text: str, providers: List[str], user_id: str = None) -> Dict[str, Any]:
        """Process query with multiple AI providers.
        
        Args:
            text: User query text
            providers: List of provider names to use
            user_id: User identifier for logging
        
        Returns:
            Dict with response, provider, and confidence
        """
        responses = {}
        errors = {}
        
        # Get responses from all providers
        for provider in providers:
            try:
                if provider == 'chatgpt':
                    response = self.chatgpt.query(text)
                    responses['chatgpt'] = response
                elif provider == 'claude':
                    response = self.claude.query(text)
                    responses['claude'] = response
                elif provider == 'grok':
                    response = self.grok.query(text)
                    responses['grok'] = response
                else:
                    logger.warning(f"Unknown provider: {provider}")
            except Exception as e:
                logger.error(f"Error querying {provider}: {str(e)}")
                errors[provider] = str(e)
        
        if not responses:
            raise Exception(f"All providers failed: {errors}")
        
        # Select best response based on strategy
        if self.selection_strategy == 'best':
            return self._select_best_response(responses)
        elif self.selection_strategy == 'consensus':
            return self._select_consensus_response(responses)
        else:
            return self._select_first_response(responses)

    def _select_best_response(self, responses: Dict[str, Any]) -> Dict[str, Any]:
        """Select response with highest confidence/quality."""
        best_response = None
        best_score = -1
        best_provider = None
        
        for provider, response in responses.items():
            score = response.get('confidence', 0.5) * response.get('quality_score', 0.8)
            
            if score > best_score:
                best_score = score
                best_response = response
                best_provider = provider
        
        best_response['provider'] = best_provider
        best_response['confidence'] = best_score
        return best_response

    def _select_consensus_response(self, responses: Dict[str, Any]) -> Dict[str, Any]:
        """Select response when providers agree."""
        # For now, just use the first response
        # In future, could implement semantic similarity checking
        for provider, response in responses.items():
            response['provider'] = provider
            response['confidence'] = 0.9
            return response

    def _select_first_response(self, responses: Dict[str, Any]) -> Dict[str, Any]:
        """Select first successful response."""
        for provider, response in responses.items():
            response['provider'] = provider
            response['confidence'] = 0.7
            return response
