from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from workspace.models import RateLimitBucket
from workspace.throttling import consume_limit


class ThrottleTests(TestCase):
    def test_limit_is_persistent_digest_only_and_recovers(self):
        self.assertTrue(consume_limit('private-identity@example.test', 1, 60))
        self.assertFalse(consume_limit('private-identity@example.test', 1, 60))
        bucket = RateLimitBucket.objects.get()
        self.assertNotIn('private-identity', bucket.key)
        RateLimitBucket.objects.update(started_at=timezone.now() - timedelta(seconds=61))
        self.assertTrue(consume_limit('private-identity@example.test', 1, 60))

    def test_password_reset_rejects_excess_posts_with_retry_guidance(self):
        for _ in range(5):
            self.assertEqual(self.client.post('/accounts/password/reset/', {'email': 'none@example.test'}).status_code, 302)
        response = self.client.post('/accounts/password/reset/', {'email': 'none@example.test'})
        self.assertEqual(response.status_code, 429)
        self.assertIn('Retry-After', response)
        self.assertEqual(self.client.get('/accounts/password/reset/').status_code, 200)
