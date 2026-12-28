"""Safe provider orchestration for the legacy Jarvis backend."""

import asyncio
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai_routers.multi_ai_router import MultiAIRouter
from connectors.home_assistant_connector import HomeAssistantConnector


class TaskOrchestrator:
    """Run AI reasoning without turning model output into Home Assistant actions."""

    def __init__(self):
        self.ai_router = MultiAIRouter()
        self.ha_connector = HomeAssistantConnector()
        self.task_history: List[Dict[str, Any]] = []
        self.max_history = 100

    async def execute_conglomerated_task(
        self,
        query: str,
        user_id: str = None,
        device: str = None,
        providers: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Query configured providers; HA actions use the separate guarded-script API."""
        selected = providers if providers is not None else [
            provider.strip()
            for provider in os.getenv('AI_DEFAULT_PROVIDERS', 'chatgpt').split(',')
            if provider.strip()
        ]
        started = time.monotonic()
        result = await asyncio.to_thread(
            self.ai_router.process_query,
            query,
            selected,
            user_id,
        )
        task = {
            'task_id': f"task_{uuid.uuid4().hex[:8]}",
            'query': query,
            'response': result['text'],
            'voice_output': result['text'],
            'providers_used': result['providers_used'],
            'provider_errors': result['provider_errors'],
            'selection_strategy': result['selection_strategy'],
            'actions_executed': [],
            'execution_time': time.monotonic() - started,
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }
        self.task_history.append(task)
        self.task_history = self.task_history[-self.max_history:]
        return task

    def get_task_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        return self.task_history[-limit:]

    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        return next(
            (task for task in self.task_history if task['task_id'] == task_id),
            None,
        )
