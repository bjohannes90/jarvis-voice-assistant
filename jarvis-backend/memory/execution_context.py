"""Context manager for Jarvis memory and execution context."""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class ExecutionContext:
    """Manages context for Jarvis operations."""

    def __init__(self, memory_manager):
        """Initialize execution context."""
        self.memory = memory_manager
        self.user_context = {}
        self.session_context = {}
        self.automation_context = {}
        self.variables = {}

    def store_user_context(self, user_id: str, context: Dict[str, Any]) -> None:
        """Store user-specific context."""
        key = f"user_context/{user_id}"
        self.memory.store(key, {
            'user_id': user_id,
            'context': context,
            'updated_at': datetime.utcnow().isoformat()
        })
        logger.info(f"User context stored for {user_id}")

    def get_user_context(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve user-specific context."""
        key = f"user_context/{user_id}"
        data, _ = self.memory.retrieve(key)
        return data.get('context') if data else None

    def store_automation_history(self, automation_id: str, action: str, result: Any) -> None:
        """Store automation execution history."""
        key = f"automation_history/{automation_id}/{datetime.utcnow().isoformat()}"
        self.memory.store(key, {
            'automation_id': automation_id,
            'action': action,
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        })

    def get_automation_history(self, automation_id: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent automation history."""
        # Retrieve from memory with filters
        key_prefix = f"automation_history/{automation_id}"
        history = []
        
        # This would require querying by prefix - simplified version
        logger.info(f"Retrieved automation history for {automation_id}")
        return history

    def store_variable(self, name: str, value: Any, scope: str = 'global') -> None:
        """Store named variable."""
        key = f"variables/{scope}/{name}"
        self.memory.store(key, {
            'name': name,
            'value': value,
            'scope': scope,
            'set_at': datetime.utcnow().isoformat()
        })

    def get_variable(self, name: str, scope: str = 'global') -> Optional[Any]:
        """Retrieve named variable."""
        key = f"variables/{scope}/{name}"
        data, _ = self.memory.retrieve(key)
        return data.get('value') if data else None
