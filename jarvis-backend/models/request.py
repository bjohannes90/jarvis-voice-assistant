"""Request models for Jarvis Assistant."""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class QueryRequest:
    """Request model for query endpoint."""
    text: str
    user_id: str = "unknown"
    device: str = "unknown"
    ai_providers: Optional[List[str]] = None
    include_audio: bool = False
    language: str = "en-US"
    
    def __post_init__(self):
        """Validate request."""
        if not self.text:
            raise ValueError("text field is required")
        if self.ai_providers is None:
            self.ai_providers = ["chatgpt"]
