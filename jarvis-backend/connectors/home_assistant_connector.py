"""Home Assistant connector for controlling entities and automations."""

import logging
import os
from typing import Dict, List, Any, Optional
import aiohttp
import requests
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class HomeAssistantConnector:
    """Manages connection to Home Assistant and entity control."""

    def __init__(self):
        """Initialize HA connector."""
        self.ha_url = os.getenv('HOME_ASSISTANT_URL', 'http://homeassistant.local:8123')
        self.ha_token = os.getenv('HOME_ASSISTANT_TOKEN')
        self.session = None
        
        if not self.ha_token:
            logger.warning("Home Assistant token not configured")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers for HA API."""
        return {
            'Authorization': f'Bearer {self.ha_token}',
            'Content-Type': 'application/json'
        }

    def get_entity_state(self, entity_id: str) -> Dict[str, Any]:
        """Get current state of an entity.
        
        Args:
            entity_id: Home Assistant entity ID (e.g., 'light.living_room')
        
        Returns:
            Entity state dict with state, attributes, etc.
        """
        try:
            url = urljoin(self.ha_url, f'/api/states/{entity_id}')
            response = requests.get(
                url,
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get entity state: {str(e)}")
            raise

    def get_all_entities(self) -> Dict[str, Dict[str, Any]]:
        """Get all entities from Home Assistant."""
        try:
            url = urljoin(self.ha_url, '/api/states')
            response = requests.get(
                url,
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            states = response.json()
            
            # Organize by entity type
            entities_by_type = {}
            for state in states:
                entity_id = state.get('entity_id', '')
                entity_type = entity_id.split('.')[0] if '.' in entity_id else 'unknown'
                if entity_type not in entities_by_type:
                    entities_by_type[entity_type] = []
                entities_by_type[entity_type].append(state)
            
            return entities_by_type
        except Exception as e:
            logger.error(f"Failed to get all entities: {str(e)}")
            raise

    def call_service(self, service: str, target: Dict[str, Any] = None, data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Call a Home Assistant service.
        
        Args:
            service: Service name (e.g., 'light.turn_on')
            target: Service target (e.g., {'entity_id': 'light.living_room'})
            data: Additional data for service
        
        Returns:
            Service call result
        """
        try:
            domain, service_name = service.split('.', 1)
            url = urljoin(self.ha_url, f'/api/services/{domain}/{service_name}')
            
            payload = {}
            if target:
                payload['target'] = target
            if data:
                payload['data'] = data
            
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Service call executed: {service}")
            return result
        except Exception as e:
            logger.error(f"Service call failed: {str(e)}")
            raise

    def trigger_automation(self, automation_id: str) -> Dict[str, Any]:
        """Trigger a Home Assistant automation.
        
        Args:
            automation_id: Automation ID
        
        Returns:
            Automation trigger result
        """
        return self.call_service(
            'automation.trigger',
            target={'entity_id': f'automation.{automation_id}'}
        )

    def set_state(self, entity_id: str, state: str, attributes: Dict[str, Any] = None) -> Dict[str, Any]:
        """Set entity state directly.
        
        Args:
            entity_id: Entity ID to set
            state: New state value
            attributes: Additional attributes
        
        Returns:
            Updated entity state
        """
        try:
            url = urljoin(self.ha_url, f'/api/states/{entity_id}')
            
            payload = {'state': state}
            if attributes:
                payload['attributes'] = attributes
            
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Entity state set: {entity_id} = {state}")
            return result
        except Exception as e:
            logger.error(f"Failed to set entity state: {str(e)}")
            raise

    def get_automation_list(self) -> List[Dict[str, Any]]:
        """Get list of all automations."""
        try:
            entities = self.get_all_entities()
            automations = entities.get('automation', [])
            return automations
        except Exception as e:
            logger.error(f"Failed to get automations: {str(e)}")
            return []

    def get_scene_list(self) -> List[Dict[str, Any]]:
        """Get list of all scenes."""
        try:
            entities = self.get_all_entities()
            scenes = entities.get('scene', [])
            return scenes
        except Exception as e:
            logger.error(f"Failed to get scenes: {str(e)}")
            return []

    def activate_scene(self, scene_id: str) -> Dict[str, Any]:
        """Activate a Home Assistant scene.
        
        Args:
            scene_id: Scene ID
        
        Returns:
            Scene activation result
        """
        return self.call_service(
            'scene.turn_on',
            target={'entity_id': f'scene.{scene_id}'}
        )

    def get_device_registry(self) -> List[Dict[str, Any]]:
        """Get all registered devices."""
        try:
            url = urljoin(self.ha_url, '/api/config/device_registry/list')
            response = requests.get(
                url,
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get device registry: {str(e)}")
            return []

    def get_entity_registry(self) -> List[Dict[str, Any]]:
        """Get all registered entities."""
        try:
            url = urljoin(self.ha_url, '/api/config/entity_registry/list')
            response = requests.get(
                url,
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get entity registry: {str(e)}")
            return []

    def get_integration_list(self) -> List[Dict[str, Any]]:
        """Get all configured integrations."""
        try:
            url = urljoin(self.ha_url, '/api/config')
            response = requests.get(
                url,
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            config = response.json()
            return config.get('components', [])
        except Exception as e:
            logger.error(f"Failed to get integrations: {str(e)}")
            return []
