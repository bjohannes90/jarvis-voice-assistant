"""Provider selection and parallel execution for Jarvis."""

import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List

from .chatgpt_router import ChatGPTRouter
from .claude_router import ClaudeRouter
from .grok_router import GrokRouter

logger = logging.getLogger(__name__)


class MultiAIRouter:
    """Route a query to configured providers without trusting their output as actions."""

    def __init__(self):
        self.providers = {
            'chatgpt': ChatGPTRouter(),
            'claude': ClaudeRouter(),
            'grok': GrokRouter(),
        }
        configured_strategy = os.getenv('AI_SELECTION_STRATEGY', 'best').lower()
        self.selection_strategy = {
            'consensus': 'all',
            'best': 'priority',
        }.get(configured_strategy, configured_strategy)
        if self.selection_strategy not in {'first', 'priority', 'all'}:
            raise ValueError(
                "AI_SELECTION_STRATEGY must be one of: first, best, all, consensus"
            )

    def process_query(
        self,
        text: str,
        providers: List[str],
        user_id: str = None,
    ) -> Dict[str, Any]:
        """Query the selected providers and return a normalized response.

        ``best`` is retained as a compatibility alias for configured provider
        priority; this implementation does not claim to score model quality.
        ``consensus`` is retained as an alias for returning all responses and does
        not claim that the models agree.
        """
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must not be empty")
        if not providers:
            raise ValueError("at least one AI provider must be selected")

        selected = list(dict.fromkeys(providers))
        unknown = [name for name in selected if name not in self.providers]
        if unknown:
            raise ValueError(f"unknown AI provider: {', '.join(unknown)}")

        if self.selection_strategy == 'first':
            return self._query_first(text, selected)

        responses, errors = self._query_parallel(text, selected)
        if not responses:
            detail = ', '.join(
                f'{name}: {error}' for name, error in errors.items()
            )
            raise RuntimeError(f"All selected AI providers failed ({detail})")

        if self.selection_strategy == 'all':
            return self._select_all_responses(responses, selected, errors)
        return self._select_priority_response(responses, selected, errors)

    def _query_first(self, text: str, providers: List[str]) -> Dict[str, Any]:
        errors = {}
        for provider in providers:
            try:
                response = self.providers[provider].query(text)
                return {
                    **response,
                    'provider': provider,
                    'providers_used': [provider],
                    'provider_errors': errors,
                    'selection_strategy': 'first',
                }
            except Exception as exc:
                logger.warning("Provider %s failed (%s)", provider, type(exc).__name__)
                errors[provider] = type(exc).__name__
        detail = ', '.join(f'{name}: {error}' for name, error in errors.items())
        raise RuntimeError(f"All selected AI providers failed ({detail})")

    def _query_parallel(self, text: str, providers: List[str]):
        responses = {}
        errors = {}
        with ThreadPoolExecutor(max_workers=min(len(providers), 3)) as executor:
            futures = {
                executor.submit(self.providers[name].query, text): name
                for name in providers
            }
            for future in as_completed(futures):
                provider = futures[future]
                try:
                    responses[provider] = future.result()
                except Exception as exc:
                    logger.warning(
                        "Provider %s failed (%s)", provider, type(exc).__name__
                    )
                    errors[provider] = type(exc).__name__
        return responses, errors

    @staticmethod
    def _select_priority_response(
        responses: Dict[str, Dict[str, Any]],
        provider_order: List[str],
        errors: Dict[str, str],
    ) -> Dict[str, Any]:
        provider = next(name for name in provider_order if name in responses)
        return {
            **responses[provider],
            'provider': provider,
            'providers_used': [name for name in provider_order if name in responses],
            'provider_errors': errors,
            'selection_strategy': 'priority',
        }

    @staticmethod
    def _select_all_responses(
        responses: Dict[str, Dict[str, Any]],
        provider_order: List[str],
        errors: Dict[str, str],
    ) -> Dict[str, Any]:
        ordered = {
            name: responses[name]
            for name in provider_order
            if name in responses
        }
        text = '\n\n'.join(
            f"{name}: {response['text']}" for name, response in ordered.items()
        )
        return {
            'text': text,
            'provider': 'multiple',
            'providers_used': list(ordered),
            'provider_responses': ordered,
            'provider_errors': errors,
            'selection_strategy': 'all',
        }
