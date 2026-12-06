from django.test import SimpleTestCase


class LivenessTests(SimpleTestCase):
    def test_liveness_does_not_access_database(self):
        self.assertEqual(self.client.get('/health/live/').json(), {'status': 'ok', 'service': 'wefiles'})
        self.assertEqual(self.client.post('/health/live/').status_code, 405)
