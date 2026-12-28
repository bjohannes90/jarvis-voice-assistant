import os
import tempfile
import unittest
from unittest.mock import patch

from connectors.home_assistant_connector import HomeAssistantConnector


class FakeResponse:
    status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return [{'entity_id': 'script.jarvis_tesla_unlock'}]


class HomeAssistantConnectorTests(unittest.TestCase):
    def connector(self, directory, **overrides):
        values = {
            'HOME_ASSISTANT_URL': 'http://homeassistant.local:8123',
            'HOME_ASSISTANT_TOKEN': 'test-token',
            'HA_READ_ENTITY_ALLOWLIST': 'sensor.safe_temperature',
            'HA_ALLOWED_SCRIPTS': 'jarvis_living_room_lights,jarvis_tesla_unlock',
            'CONFIRMATION_DB_PATH': os.path.join(directory, 'pending.sqlite3'),
            'CONFIRMATION_TTL_SECONDS': '120',
            **overrides,
        }
        with patch.dict(os.environ, values, clear=True):
            return HomeAssistantConnector()

    def test_reads_only_allowlisted_entities(self):
        with tempfile.TemporaryDirectory() as directory:
            connector = self.connector(directory)
            with patch('connectors.home_assistant_connector.requests.request') as request:
                request.return_value = FakeResponse()
                with self.assertRaises(PermissionError):
                    connector.get_entity_state('lock.front_door')
                request.assert_not_called()

    def test_high_consequence_script_requires_a_one_time_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            connector = self.connector(
                directory,
                JARVIS_CONFIRMATION_KEY='confirmation-secret',
            )
            with patch.dict(os.environ, {'JARVIS_CONFIRMATION_KEY': 'confirmation-secret'}):
                queued = connector.request_guarded_script('jarvis_tesla_unlock')
                self.assertEqual(queued['status'], 'confirmation_required')

                with patch('connectors.home_assistant_connector.requests.request') as request:
                    request.return_value = FakeResponse()
                    result = connector.confirm_guarded_script(
                        queued['confirmation_id'],
                        queued['confirmation_prompt'],
                        'confirmation-secret',
                    )
                    self.assertEqual(result['status'], 'triggered')
                    request.assert_called_once()

                with self.assertRaisesRegex(ValueError, 'no longer pending'):
                    connector.confirm_guarded_script(
                        queued['confirmation_id'],
                        queued['confirmation_prompt'],
                        'confirmation-secret',
                    )

    def test_wrong_confirmation_does_not_execute_script(self):
        with tempfile.TemporaryDirectory() as directory:
            connector = self.connector(
                directory,
                JARVIS_CONFIRMATION_KEY='confirmation-secret',
            )
            with patch.dict(os.environ, {'JARVIS_CONFIRMATION_KEY': 'confirmation-secret'}):
                queued = connector.request_guarded_script('jarvis_tesla_unlock')
                with patch('connectors.home_assistant_connector.requests.request') as request:
                    with self.assertRaises(PermissionError):
                        connector.confirm_guarded_script(
                            queued['confirmation_id'],
                            'Unlock the house now?',
                            'confirmation-secret',
                        )
                    request.assert_not_called()

    def test_expired_confirmation_never_executes(self):
        with tempfile.TemporaryDirectory() as directory:
            connector = self.connector(
                directory,
                JARVIS_CONFIRMATION_KEY='confirmation-secret',
            )
            with patch.dict(os.environ, {'JARVIS_CONFIRMATION_KEY': 'confirmation-secret'}):
                with patch(
                    'connectors.home_assistant_connector.time.time',
                    side_effect=[1000, 1121],
                ):
                    queued = connector.request_guarded_script('jarvis_tesla_unlock')
                    with patch('connectors.home_assistant_connector.requests.request') as request:
                        with self.assertRaises(TimeoutError):
                            connector.confirm_guarded_script(
                                queued['confirmation_id'],
                                queued['confirmation_prompt'],
                                'confirmation-secret',
                            )
                        request.assert_not_called()

    def test_temperature_inputs_are_bounded_and_require_configured_bounds(self):
        with patch.dict(
            os.environ,
            {'HA_HOME_TEMP_MIN': '65', 'HA_HOME_TEMP_MAX': '75'},
            clear=True,
        ):
            self.assertEqual(
                HomeAssistantConnector._validated_script_inputs(
                    'jarvis_set_house_temperature', {'temperature': 70}
                ),
                {'temperature': 70.0},
            )
            with self.assertRaisesRegex(ValueError, 'between 65 and 75'):
                HomeAssistantConnector._validated_script_inputs(
                    'jarvis_set_house_temperature', {'temperature': 80}
                )

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, 'bounds must be configured'):
                HomeAssistantConnector._validated_script_inputs(
                    'jarvis_set_house_temperature', {'temperature': 70}
                )


if __name__ == '__main__':
    unittest.main()
