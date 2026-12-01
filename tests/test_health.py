from unittest.mock import patch
from django.db import DatabaseError
from django.test import TestCase


class HealthTests(TestCase):
    def test_healthy_response_is_minimal_and_not_cached(self):
        response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
        self.assertIn('no-store', response['Cache-Control'])

    def test_database_failure_does_not_expose_details(self):
        with patch('config.health.connection.cursor', side_effect=DatabaseError('private connection details')):
            response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'unavailable'})
        self.assertNotContains(response, 'private connection details', status_code=503)

    def test_probe_rejects_post(self):
        self.assertEqual(self.client.post('/healthz/').status_code, 405)
