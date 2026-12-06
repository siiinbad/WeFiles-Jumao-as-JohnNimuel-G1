from unittest.mock import patch
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from accounts.models import User
from accounts.tokens import verification_token


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class VerificationTests(TestCase):
    def link(self, user):
        return reverse('accounts:verify', kwargs={'uidb64': urlsafe_base64_encode(force_bytes(user.pk)), 'token': verification_token.make_token(user)})

    def test_new_registrations_require_both_verification_and_approval(self):
        self.client.post('/accounts/register/', {'username': 'verify', 'email': 'verify@example.test', 'password1': 'Verify-pass!374', 'password2': 'Verify-pass!374'})
        user = User.objects.get(username='verify')
        self.assertTrue(user.email_verification_required)
        self.assertFalse(user.email_confirmed)
        self.assertEqual(len(mail.outbox), 1)
        link = self.link(user)
        self.client.get(link)
        user.refresh_from_db()
        self.assertIsNone(user.email_verified_at)
        self.assertEqual(self.client.post(link).status_code, 302)
        self.assertFalse(self.client.login(username=user.username, password='Verify-pass!374'))
        user.refresh_from_db()
        user.account_status, user.is_active = 'APPROVED', True
        user.save()
        self.assertTrue(self.client.login(username=user.username, password='Verify-pass!374'))
        self.assertContains(self.client.get(link), 'already used')

    def test_existing_account_access_is_preserved(self):
        user = User.objects.create_user('existing', 'existing@example.test', 'Existing-pass!374', account_status='APPROVED')
        self.assertTrue(self.client.login(username=user.username, password='Existing-pass!374'))

    def test_email_change_retains_current_address_until_confirmed(self):
        user = User.objects.create_user('existing', 'existing@example.test', 'Existing-pass!374', account_status='APPROVED')
        self.client.force_login(user)
        self.client.post('/accounts/profile/', {'first_name': 'Name', 'last_name': '', 'email': 'new@example.test'})
        user.refresh_from_db()
        self.assertEqual(user.email, 'existing@example.test')
        self.assertEqual(user.pending_email, 'new@example.test')
        self.client.post(self.link(user))
        user.refresh_from_db()
        self.assertEqual(user.email, 'new@example.test')
        self.assertEqual(user.pending_email, '')

    def test_invalid_link_and_resend_are_safe(self):
        self.assertEqual(self.client.post('/accounts/verify/invalid/no-token/').status_code, 400)
        self.assertEqual(self.client.post('/accounts/verify/resend/', {'email': 'nobody@example.test'}).status_code, 302)
