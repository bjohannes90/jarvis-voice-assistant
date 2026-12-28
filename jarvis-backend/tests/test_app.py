import os
import unittest
from unittest.mock import patch

import app


class AppRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def test_health_is_public(self):
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)

    def test_api_routes_fail_closed_without_api_key_configuration(self):
        with patch.dict(os.environ, {'API_KEY': ''}):
            response = self.client.get('/api/ai-providers')
        self.assertEqual(response.status_code, 503)

    def test_api_routes_reject_invalid_api_key(self):
        with patch.dict(os.environ, {'API_KEY': 'expected-key'}):
            response = self.client.get(
                '/api/ai-providers',
                headers={'X-API-Key': 'wrong-key'},
            )
        self.assertEqual(response.status_code, 401)

    def test_guarded_script_route_uses_script_boundary(self):
        with patch.dict(os.environ, {'API_KEY': 'expected-key'}), patch.object(
            app.ha_connector,
            'request_guarded_script',
            return_value={
                'status': 'confirmation_required',
                'confirmation_id': 'one-time-id',
            },
        ) as request_script:
            response = self.client.post(
                '/api/ha/scripts/jarvis_tesla_unlock',
                headers={'X-API-Key': 'expected-key'},
                json={},
            )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json['status'], 'confirmation_required')
        request_script.assert_called_once()

    def test_guarded_script_rejects_missing_json_body(self):
        with patch.dict(os.environ, {'API_KEY': 'expected-key'}), patch.object(
            app.ha_connector,
            'request_guarded_script',
        ) as request_script:
            response = self.client.post(
                '/api/ha/scripts/jarvis_all_lights_off',
                headers={'X-API-Key': 'expected-key'},
            )

        self.assertEqual(response.status_code, 400)
        request_script.assert_not_called()


if __name__ == '__main__':
    unittest.main()
