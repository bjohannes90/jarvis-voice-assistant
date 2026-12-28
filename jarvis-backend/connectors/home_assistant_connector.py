"""Allowlisted Home Assistant reads and guarded-script execution."""

import logging
import json
import os
import re
import hmac
import math
import secrets
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Dict, List
from pathlib import Path
from urllib.parse import urljoin

import requests

logger = logging.getLogger(__name__)

GUARDED_SCRIPTS = {
    'jarvis_kitchen_lights': False,
    'jarvis_living_room_lights': False,
    'jarvis_garage_lights': False,
    'jarvis_living_room_fan': False,
    'jarvis_all_lights_off': False,
    'jarvis_night_mode': False,
    'jarvis_ghost_mode': False,
    'jarvis_set_house_temperature': False,
    'jarvis_set_garage_temperature': False,
    'jarvis_energy_status': False,
    'jarvis_tesla_status': False,
    'jarvis_tesla_lock': False,
    'jarvis_tesla_unlock': True,
    'jarvis_tesla_start': True,
    'jarvis_tesla_open_trunk': True,
    'jarvis_tesla_open_frunk': True,
    'jarvis_tesla_homelink': True,
    'jarvis_lock_house': False,
    'jarvis_unlock_house': True,
    'jarvis_siren': True,
}

CONFIRMATION_PROMPTS = {
    'jarvis_tesla_unlock': 'Unlock the Tesla doors now?',
    'jarvis_tesla_start': 'Start the Tesla remotely now?',
    'jarvis_tesla_open_trunk': 'Open the Tesla trunk now?',
    'jarvis_tesla_open_frunk': 'Open the Tesla frunk now?',
    'jarvis_tesla_homelink': 'Activate Tesla Homelink now?',
    'jarvis_unlock_house': 'Unlock the house now?',
    'jarvis_siren': 'Sound the home siren now?',
}

ENTITY_ID_PATTERN = re.compile(r'^[a-z_]+\.[a-z0-9_]+$')


class HomeAssistantConnector:
    """Communicate with HA using an explicit entity and script allowlist."""

    def __init__(self):
        self.ha_url = os.getenv(
            'HOME_ASSISTANT_URL', 'http://homeassistant.local:8123'
        ).rstrip('/')
        self.ha_token = os.getenv('HOME_ASSISTANT_TOKEN')
        self.read_allowlist = self._csv_env('HA_READ_ENTITY_ALLOWLIST')
        self.script_allowlist = self._csv_env('HA_ALLOWED_SCRIPTS')
        self.timeout = float(os.getenv('HA_API_TIMEOUT', '10'))
        self.confirmation_db_path = Path(
            os.getenv('CONFIRMATION_DB_PATH', './data/confirmations.sqlite3')
        )
        self.confirmation_ttl = int(os.getenv('CONFIRMATION_TTL_SECONDS', '120'))
        if not 1 <= self.confirmation_ttl <= 600:
            raise ValueError("CONFIRMATION_TTL_SECONDS must be between 1 and 600")
        if not math.isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("HA_API_TIMEOUT must be positive")

    @staticmethod
    def _csv_env(name: str) -> set:
        return {
            item.strip()
            for item in os.getenv(name, '').split(',')
            if item.strip()
        }

    def _headers(self) -> Dict[str, str]:
        if not self.ha_token:
            raise RuntimeError("Home Assistant access is not configured")
        return {
            'Authorization': f'Bearer {self.ha_token}',
            'Content-Type': 'application/json',
        }

    def _request(self, method: str, path: str, **kwargs):
        response = requests.request(
            method,
            urljoin(f'{self.ha_url}/', path.lstrip('/')),
            headers=self._headers(),
            timeout=self.timeout,
            allow_redirects=False,
            **kwargs,
        )
        if 300 <= response.status_code < 400:
            raise RuntimeError("Home Assistant redirects are disabled")
        response.raise_for_status()
        return response.json()

    def probe(self) -> str:
        """Test HA API authentication without requesting states or executing services."""
        if not self.ha_token:
            return "unconfigured"
        try:
            data = self._request("GET", "/api/")
            if isinstance(data, dict) and data.get("message") == "API running.":
                return "reachable"
            return "unexpected_response"
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code in (401, 403):
                return "access_denied"
            return "unavailable"
        except (requests.RequestException, RuntimeError, ValueError):
            return "unavailable"

    def get_entity_state(self, entity_id: str) -> Dict[str, Any]:
        """Return state only for an explicitly configured read entity."""
        if not ENTITY_ID_PATTERN.fullmatch(entity_id):
            raise ValueError("Invalid Home Assistant entity ID")
        if entity_id not in self.read_allowlist:
            raise PermissionError("Entity is not in HA_READ_ENTITY_ALLOWLIST")
        return self._request('GET', f'/api/states/{entity_id}')

    def get_all_entities(self) -> Dict[str, List[Dict[str, Any]]]:
        """Read only explicitly configured entities; never enumerate all HA state."""
        entities: Dict[str, List[Dict[str, Any]]] = {}
        for entity_id in sorted(self.read_allowlist):
            state = self.get_entity_state(entity_id)
            domain = entity_id.split('.', 1)[0]
            entities.setdefault(domain, []).append(state)
        return entities

    def request_guarded_script(
        self,
        script_name: str,
        inputs: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Run a low-risk script or create a one-time user-confirmation request."""
        if script_name not in GUARDED_SCRIPTS:
            raise ValueError("Unknown JARVIS guarded script")
        if script_name not in self.script_allowlist:
            raise PermissionError("Script is not in HA_ALLOWED_SCRIPTS")
        if not self.ha_token:
            raise RuntimeError("Home Assistant access is not configured")

        requires_confirmation = GUARDED_SCRIPTS[script_name]
        variables = self._validated_script_inputs(
            script_name, {} if inputs is None else inputs
        )
        if requires_confirmation:
            if not os.getenv('JARVIS_CONFIRMATION_KEY'):
                raise PermissionError(
                    "High-consequence actions are disabled until confirmation is configured"
                )
            return self._create_confirmation(script_name, variables)
        return self._execute_guarded_script(script_name, variables)

    def confirm_guarded_script(
        self,
        confirmation_id: str,
        confirmation_phrase: str,
        confirmation_key: str,
    ) -> Dict[str, Any]:
        """Consume a pending, expiring confirmation once before executing its script."""
        expected_key = os.getenv('JARVIS_CONFIRMATION_KEY', '')
        if not expected_key or not confirmation_key or not hmac.compare_digest(
            confirmation_key.encode('utf-8'), expected_key.encode('utf-8')
        ):
            raise PermissionError("Independent confirmation is required")
        if not confirmation_id or not confirmation_phrase:
            raise ValueError("confirmation_id and confirmation_phrase are required")

        expired = False
        with self._confirmation_db() as connection:
            connection.execute('BEGIN IMMEDIATE')
            row = connection.execute(
                'SELECT script_name, inputs_json, confirmation_phrase, expires_at, status '
                'FROM pending_confirmations WHERE confirmation_id = ?',
                (confirmation_id,),
            ).fetchone()
            if row is None:
                raise ValueError("Confirmation request not found")
            script_name, inputs_json, expected_phrase, expires_at, status = row
            if status != 'pending':
                raise ValueError("Confirmation request is no longer pending")
            if expires_at <= time.time():
                connection.execute(
                    "UPDATE pending_confirmations SET status = 'expired' "
                    'WHERE confirmation_id = ?',
                    (confirmation_id,),
                )
                expired = True
            else:
                if not hmac.compare_digest(
                    confirmation_phrase.encode('utf-8'),
                    expected_phrase.encode('utf-8'),
                ):
                    raise PermissionError("Confirmation phrase does not match")
                connection.execute(
                    "UPDATE pending_confirmations SET status = 'consumed' "
                    'WHERE confirmation_id = ?',
                    (confirmation_id,),
                )

        if expired:
            raise TimeoutError("Confirmation request expired")
        variables = self._validated_script_inputs(
            script_name, json.loads(inputs_json)
        )
        return self._execute_guarded_script(
            script_name,
            variables,
            requires_confirmation=True,
        )

    def _create_confirmation(
        self,
        script_name: str,
        variables: Dict[str, Any],
    ) -> Dict[str, Any]:
        confirmation_id = secrets.token_urlsafe(24)
        prompt = CONFIRMATION_PROMPTS[script_name]
        expires_at = time.time() + self.confirmation_ttl
        with self._confirmation_db() as connection:
            connection.execute(
                'INSERT INTO pending_confirmations '
                '(confirmation_id, script_name, inputs_json, confirmation_phrase, '
                'expires_at, status) VALUES (?, ?, ?, ?, ?, ?)',
                (
                    confirmation_id,
                    script_name,
                    json.dumps(variables, sort_keys=True),
                    prompt,
                    expires_at,
                    'pending',
                ),
            )
        return {
            'status': 'confirmation_required',
            'confirmation_id': confirmation_id,
            'script': f'script.{script_name}',
            'confirmation_prompt': prompt,
            'expires_in_seconds': self.confirmation_ttl,
        }

    @contextmanager
    def _confirmation_db(self):
        self.confirmation_db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.confirmation_db_path, timeout=5)
        try:
            connection.execute(
                'CREATE TABLE IF NOT EXISTS pending_confirmations ('
                'confirmation_id TEXT PRIMARY KEY, '
                'script_name TEXT NOT NULL, '
                'inputs_json TEXT NOT NULL, '
                'confirmation_phrase TEXT NOT NULL, '
                'expires_at REAL NOT NULL, '
                'status TEXT NOT NULL)'
            )
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _execute_guarded_script(
        self,
        script_name: str,
        variables: Dict[str, Any],
        requires_confirmation: bool = False,
    ) -> Dict[str, Any]:
        if script_name not in GUARDED_SCRIPTS:
            raise ValueError("Unknown JARVIS guarded script")
        if script_name not in self.script_allowlist:
            raise PermissionError("Script is not in HA_ALLOWED_SCRIPTS")
        if GUARDED_SCRIPTS[script_name] and not requires_confirmation:
            raise PermissionError("High-consequence scripts require confirmation")
        result = self._request(
            'POST',
            '/api/services/script/turn_on',
            json={
                'entity_id': f'script.{script_name}',
                'variables': variables,
            },
        )
        logger.info("Triggered approved JARVIS script %s", script_name)
        return {
            'script': f'script.{script_name}',
            'status': 'triggered',
            'requires_confirmation': requires_confirmation,
            'result': result,
        }

    @staticmethod
    def _validated_script_inputs(
        script_name: str,
        inputs: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not isinstance(inputs, dict):
            raise ValueError("Script inputs must be an object")

        if script_name in {
            'jarvis_set_house_temperature',
            'jarvis_set_garage_temperature',
        }:
            if set(inputs) != {'temperature'}:
                raise ValueError("Temperature scripts require only a temperature")
            prefix = (
                'HA_HOME_TEMP'
                if script_name == 'jarvis_set_house_temperature'
                else 'HA_GARAGE_TEMP'
            )
            if isinstance(inputs['temperature'], bool):
                raise ValueError("temperature must be numeric")
            try:
                minimum = float(os.environ[f'{prefix}_MIN'])
                maximum = float(os.environ[f'{prefix}_MAX'])
            except (KeyError, ValueError) as exc:
                raise RuntimeError(
                    f"{prefix} bounds must be configured"
                ) from exc
            try:
                temperature = float(inputs['temperature'])
            except (TypeError, ValueError) as exc:
                raise ValueError("temperature must be numeric") from exc
            if (
                not math.isfinite(minimum)
                or not math.isfinite(maximum)
                or not math.isfinite(temperature)
                or minimum > maximum
                or not minimum <= temperature <= maximum
            ):
                raise ValueError(
                    f"Temperature must be between {minimum:g} and {maximum:g}"
                )
            return {'temperature': temperature}

        if inputs:
            raise ValueError("This guarded script does not accept inputs")
        return {}
