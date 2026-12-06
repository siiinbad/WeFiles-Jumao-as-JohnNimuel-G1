import re
from unittest.mock import patch
from django.core import mail
from django.test import TestCase, override_settings
from accounts.models import User


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="http://testserver")
class RecoveryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="recover", email="recover@example.test", password="Original-pass!374", account_status="APPROVED")

    def test_reset_link_changes_password_once(self):
        response = self.client.post('/accounts/password/reset/', {'email': self.user.email})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        url = re.search(r'http://testserver(\S+)', mail.outbox[0].body).group(1)
        response = self.client.get(url)
        confirm = response.url
        self.assertEqual(self.client.post(confirm, {'new_password1': 'New-long-pass!374', 'new_password2': 'New-long-pass!374'}).status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('New-long-pass!374'))
        self.assertContains(self.client.get(url), 'expired')

    def test_unknown_email_and_delivery_failure_have_same_redirect(self):
        expected = self.client.post('/accounts/password/reset/', {'email': 'unknown@example.test'}).url
        with patch('django.core.mail.EmailMultiAlternatives.send', side_effect=OSError):
            self.assertEqual(self.client.post('/accounts/password/reset/', {'email': self.user.email}).url, expected)

    def test_change_password_requires_login_and_current_password(self):
        self.assertEqual(self.client.get('/accounts/password/change/').status_code, 302)
        self.client.force_login(self.user)
        bad = self.client.post('/accounts/password/change/', {'old_password': 'wrong', 'new_password1': 'New-long-pass!374', 'new_password2': 'New-long-pass!374'})
        self.assertEqual(bad.status_code, 200)
        self.assertEqual(self.client.post('/accounts/password/change/', {'old_password': 'Original-pass!374', 'new_password1': 'New-long-pass!374', 'new_password2': 'New-long-pass!374'}).status_code, 302)
        self.assertEqual(self.client.get('/accounts/profile/').status_code, 200)

    def test_sign_in_accepts_email_without_granting_pending_access(self):
        self.assertTrue(self.client.login(username=self.user.email.upper(), password='Original-pass!374'))
        self.client.logout()
        self.user.account_status, self.user.is_active = 'PENDING', False
        self.user.save()
        self.assertFalse(self.client.login(username=self.user.email, password='Original-pass!374'))
