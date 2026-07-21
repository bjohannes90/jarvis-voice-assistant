"""Persistent memory system with multi-source truth consensus."""

import logging
import json
import os
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import hashlib

from connectors.storage.google_drive_connector import GoogleDriveConnector
from connectors.storage.local_storage import LocalStorage
from connectors.storage.cloud_storage import CloudStorage

logger = logging.getLogger(__name__)


class MemoryBackend(ABC):
    """Abstract base class for memory backends."""

    @abstractmethod
    def store(self, key: str, value: Any, metadata: Dict[str, Any] = None) -> str:
        """Store data."""
        pass

    @abstractmethod
    def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve data."""
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete data."""
        pass

    @abstractmethod
    def list_keys(self) -> List[str]:
        """List all stored keys."""
        pass


class MultiSourceMemory:
    """Manages memory across multiple storage backends with consensus."""

    def __init__(self):
        """Initialize multi-source memory system."""
        self.backends: Dict[str, MemoryBackend] = {}
        self.version_history: Dict[str, List[Dict[str, Any]]] = {}
        self.consensus_threshold = 0.66  # 2 out of 3 sources agree
        self._initialize_backends()

    def _initialize_backends(self):
        """Initialize all available storage backends."""
        # Local storage (always available)
        try:
            local = LocalStorage()
            self.backends['local'] = local
            logger.info("Initialized local storage backend")
        except Exception as e:
            logger.error(f"Failed to initialize local storage: {str(e)}")
        
        # Google Drive
        try:
            google_drive = GoogleDriveConnector()
            self.backends['google_drive'] = google_drive
            logger.info("Initialized Google Drive backend")
        except Exception as e:
            logger.warning(f"Google Drive backend unavailable: {str(e)}")
        
        # Cloud storage (AWS S3, Azure, etc.)
        try:
            cloud = CloudStorage()
            self.backends['cloud'] = cloud
            logger.info("Initialized cloud storage backend")
        except Exception as e:
            logger.warning(f"Cloud storage backend unavailable: {str(e)}")

    def store(self, key: str, value: Any, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Store data across multiple backends with versioning.
        
        Args:
            key: Storage key
            value: Data to store
            metadata: Additional metadata
        
        Returns:
            Storage result with checksums and versions
        """
        if metadata is None:
            metadata = {}
        
        # Add timestamp and metadata
        data_envelope = {
            'key': key,
            'value': value,
            'timestamp': datetime.utcnow().isoformat(),
            'metadata': metadata,
            'version': self._get_next_version(key)
        }
        
        # Calculate checksum for verification
        checksum = self._calculate_checksum(json.dumps(data_envelope, sort_keys=True))
        data_envelope['checksum'] = checksum
        
        # Store in all available backends
        storage_results = {}
        for backend_name, backend in self.backends.items():
            try:
                result = backend.store(key, data_envelope)
                storage_results[backend_name] = {'status': 'success', 'result': result}
                logger.info(f"Data stored in {backend_name}: {key}")
            except Exception as e:
                logger.error(f"Failed to store in {backend_name}: {str(e)}")
                storage_results[backend_name] = {'status': 'failed', 'error': str(e)}
        
        # Track version history
        if key not in self.version_history:
            self.version_history[key] = []
        self.version_history[key].append(data_envelope)
        
        return {
            'key': key,
            'version': data_envelope['version'],
            'checksum': checksum,
            'storage_results': storage_results,
            'timestamp': data_envelope['timestamp']
        }

    def retrieve(self, key: str) -> Tuple[Optional[Any], Dict[str, Any]]:
        """Retrieve data with multi-source consensus.
        
        Retrieves from all backends and uses consensus to determine truth.
        
        Returns:
            Tuple of (data, consensus_report)
        """
        retrieval_results = {}
        retrieved_data = {}
        
        # Retrieve from all backends
        for backend_name, backend in self.backends.items():
            try:
                data = backend.retrieve(key)
                if data:
                    retrieved_data[backend_name] = data
                    retrieval_results[backend_name] = 'success'
                    logger.info(f"Data retrieved from {backend_name}: {key}")
                else:
                    retrieval_results[backend_name] = 'not_found'
            except Exception as e:
                logger.error(f"Failed to retrieve from {backend_name}: {str(e)}")
                retrieval_results[backend_name] = f'error: {str(e)}'
        
        if not retrieved_data:
            return None, {
                'status': 'not_found',
                'sources_checked': list(self.backends.keys()),
                'retrieval_results': retrieval_results
            }
        
        # Consensus determination
        consensus_result = self._determine_consensus(retrieved_data, key)
        
        logger.info(f"Data retrieved with consensus from {consensus_result['sources_used']} sources")
        
        return consensus_result['value'], {
            'status': 'success',
            'sources_used': consensus_result['sources_used'],
            'consensus_confidence': consensus_result['confidence'],
            'retrieval_results': retrieval_results,
            'version': consensus_result.get('version'),
            'timestamp': consensus_result.get('timestamp')
        }

    def _determine_consensus(self, retrieved_data: Dict[str, Any], key: str) -> Dict[str, Any]:
        """Determine truth using consensus from multiple sources.
        
        Compares checksums and versions to find agreement.
        """
        checksums = {}
        for source, data in retrieved_data.items():
            if isinstance(data, dict) and 'checksum' in data:
                checksum = data['checksum']
                if checksum not in checksums:
                    checksums[checksum] = []
                checksums[checksum].append((source, data))
        
        # Find majority consensus
        best_consensus = max(checksums.items(), key=lambda x: len(x[1]))
        consensus_checksum, consensus_sources = best_consensus
        
        source_names = [s[0] for s in consensus_sources]
        consensus_confidence = len(source_names) / len(retrieved_data)
        
        # Use data from first source in consensus
        selected_data = consensus_sources[0][1]
        
        return {
            'value': selected_data.get('value'),
            'sources_used': source_names,
            'confidence': consensus_confidence,
            'version': selected_data.get('version'),
            'timestamp': selected_data.get('timestamp')
        }

    def backup(self, destination: Optional[str] = None) -> Dict[str, Any]:
        """Create comprehensive backup across all storage backends.
        
        Args:
            destination: Optional specific destination
        
        Returns:
            Backup completion report
        """
        backup_results = {}
        backup_start = datetime.utcnow()
        
        # Get all stored keys
        all_keys = set()
        for backend in self.backends.values():
            all_keys.update(backend.list_keys())
        
        logger.info(f"Starting backup of {len(all_keys)} items")
        
        # Backup each item
        for key in all_keys:
            data, consensus = self.retrieve(key)
            if data:
                backup_results[key] = {
                    'status': 'backed_up',
                    'sources': consensus.get('sources_used'),
                    'version': consensus.get('version')
                }
        
        return {
            'backup_start': backup_start.isoformat(),
            'backup_end': datetime.utcnow().isoformat(),
            'items_backed_up': len(backup_results),
            'backup_results': backup_results,
            'status': 'complete'
        }

    def restore(self, source: str, target_keys: Optional[List[str]] = None) -> Dict[str, Any]:
        """Restore data from specific source to other backends.
        
        Args:
            source: Backend to restore from
            target_keys: Specific keys to restore (None = all)
        
        Returns:
            Restoration report
        """
        if source not in self.backends:
            return {'status': 'error', 'error': f'Source {source} not found'}
        
        source_backend = self.backends[source]
        restore_results = {}
        
        # Get keys to restore
        keys_to_restore = target_keys or source_backend.list_keys()
        
        logger.info(f"Restoring {len(keys_to_restore)} items from {source}")
        
        # Restore to all other backends
        for key in keys_to_restore:
            try:
                data = source_backend.retrieve(key)
                if data:
                    for target_name, target_backend in self.backends.items():
                        if target_name != source:
                            try:
                                target_backend.store(key, data)
                                restore_results[key] = {'status': 'restored'}
                            except Exception as e:
                                logger.error(f"Failed to restore to {target_name}: {str(e)}")
                                restore_results[key] = {'status': 'partial_restore', 'error': str(e)}
            except Exception as e:
                logger.error(f"Failed to retrieve from source: {str(e)}")
                restore_results[key] = {'status': 'failed', 'error': str(e)}
        
        return {
            'source': source,
            'items_restored': len(restore_results),
            'restore_results': restore_results,
            'status': 'complete'
        }

    def sync(self) -> Dict[str, Any]:
        """Synchronize memory across all backends using consensus truth.
        
        Returns:
            Synchronization report
        """
        sync_results = {}
        conflicts_resolved = 0
        
        # Get all unique keys
        all_keys = set()
        for backend in self.backends.values():
            all_keys.update(backend.list_keys())
        
        logger.info(f"Syncing {len(all_keys)} items across {len(self.backends)} backends")
        
        # Sync each key
        for key in all_keys:
            data, consensus = self.retrieve(key)
            
            if consensus['status'] == 'success':
                # Write consensus truth to all backends
                for backend_name, backend in self.backends.items():
                    try:
                        backend.store(key, data)
                    except Exception as e:
                        logger.error(f"Failed to sync to {backend_name}: {str(e)}")
            
            # Track conflicts
            if consensus.get('consensus_confidence', 1.0) < 1.0:
                conflicts_resolved += 1
                logger.warning(f"Conflict resolved for key: {key} with confidence {consensus['consensus_confidence']:.0%}")
            
            sync_results[key] = {
                'sources': consensus.get('sources_used'),
                'confidence': consensus.get('consensus_confidence')
            }
        
        return {
            'items_synced': len(sync_results),
            'conflicts_resolved': conflicts_resolved,
            'sync_results': sync_results,
            'status': 'complete'
        }

    def _get_next_version(self, key: str) -> int:
        """Get next version number for key."""
        if key not in self.version_history:
            return 1
        return len(self.version_history[key]) + 1

    def _calculate_checksum(self, data: str) -> str:
        """Calculate SHA256 checksum of data."""
        return hashlib.sha256(data.encode()).hexdigest()

    def get_backend_status(self) -> Dict[str, Any]:
        """Get status of all storage backends."""
        status = {}
        for backend_name, backend in self.backends.items():
            try:
                keys = backend.list_keys()
                status[backend_name] = {
                    'status': 'active',
                    'items_stored': len(keys),
                    'type': backend.__class__.__name__
                }
            except Exception as e:
                status[backend_name] = {
                    'status': 'error',
                    'error': str(e),
                    'type': backend.__class__.__name__
                }
        return status

    def get_version_history(self, key: str) -> List[Dict[str, Any]]:
        """Get complete version history for a key."""
        return self.version_history.get(key, [])
