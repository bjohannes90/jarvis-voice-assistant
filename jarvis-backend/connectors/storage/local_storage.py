"""Local file storage backend."""

import logging
import os
import json
from typing import Dict, List, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class LocalStorage:
    """Local file system storage backend."""

    def __init__(self):
        """Initialize local storage."""
        self.storage_dir = os.getenv('LOCAL_STORAGE_DIR', './memory_storage')
        Path(self.storage_dir).mkdir(parents=True, exist_ok=True)
        logger.info(f"Local storage initialized at {self.storage_dir}")

    def store(self, key: str, value: Any) -> str:
        """Store data locally.
        
        Args:
            key: Storage key (used as filename)
            value: Data to store
        
        Returns:
            File path
        """
        try:
            file_path = os.path.join(self.storage_dir, f"{key}.json")
            
            # Create subdirectories if needed
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w') as f:
                json.dump(value, f, indent=2)
            
            logger.info(f"Data stored locally: {key}")
            return file_path
        except Exception as e:
            logger.error(f"Failed to store locally: {str(e)}")
            raise

    def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve data locally.
        
        Args:
            key: Storage key
        
        Returns:
            Retrieved data or None
        """
        try:
            file_path = os.path.join(self.storage_dir, f"{key}.json")
            
            if not os.path.exists(file_path):
                return None
            
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            logger.info(f"Data retrieved locally: {key}")
            return data
        except Exception as e:
            logger.error(f"Failed to retrieve locally: {str(e)}")
            return None

    def delete(self, key: str) -> bool:
        """Delete data locally.
        
        Args:
            key: Storage key
        
        Returns:
            Success status
        """
        try:
            file_path = os.path.join(self.storage_dir, f"{key}.json")
            
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Data deleted locally: {key}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete locally: {str(e)}")
            return False

    def list_keys(self) -> List[str]:
        """List all keys locally."""
        try:
            keys = []
            for root, dirs, files in os.walk(self.storage_dir):
                for file in files:
                    if file.endswith('.json'):
                        relative_path = os.path.relpath(os.path.join(root, file), self.storage_dir)
                        key = relative_path.replace('.json', '').replace(os.sep, '/')
                        keys.append(key)
            
            logger.info(f"Listed {len(keys)} keys locally")
            return keys
        except Exception as e:
            logger.error(f"Failed to list keys locally: {str(e)}")
            return []
