from unittest.mock import patch

from django.test import TestCase

from accounts.models import User
from accounts.services import change_account_access
from workspace.models import Notification

PASSWORD = "Contact-account-pass!374"


class ContactEmailTests(TestCase):
    def register(self, **changes):
        return self.client.post('/accounts/register/', {
            'username': 'newmember', 'email': 'NewMember@Example.test',
            'password1': PASSWORD, 'password2': PASSWORD, **changes,
        })

    def test_registration_keeps_contact_email_without_sending_email(self):
        with patch('django.core.mail.send_mail') as send:
            self.assertRedirects(self.register(), '/accounts/registered/')
        send.assert_not_called()
        account = User.objects.get(username='newmember')
        self.assertEqual(account.email, 'newmember@example.test')
        self.assertEqual((account.role, account.account_status, account.is_active), ('member', 'PENDING', False))
        self.assertTrue(account.check_password(PASSWORD))
        self.assertFalse(self.client.login(username=account.username, password=PASSWORD))

    def test_admin_approval_alone_enables_login_and_workspace_features(self):
        admin = User.objects.create_user('approver', 'approver@example.test', PASSWORD, role='admin', account_status='APPROVED')
        self.register()
        account = User.objects.get(username='newmember')
        self.assertTrue(Notification.objects.filter(recipient=admin, kind='registration').exists())
        change_account_access(admin, account.pk, role='member', account_status='APPROVED', version=0)
        self.assertTrue(self.client.login(username='NEWMEMBER@example.test', password=PASSWORD))
        for path in ['/accounts/dashboard/member/', '/accounts/profile/', '/vault/', '/chat/']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_contact_email_is_required_and_validated(self):
        for value in ['', 'not-an-email']:
            with self.subTest(email=value):
                response = self.register(email=value)
                self.assertEqual(response.status_code, 200)
                self.assertIn('email', response.context['form'].errors)
        self.assertFalse(User.objects.exists())

    def test_profile_updates_contact_email_immediately_without_sending(self):
        account = User.objects.create_user('member', 'old@example.test', PASSWORD, account_status='APPROVED')
        self.client.force_login(account)
        with patch('django.core.mail.send_mail') as send:
            self.assertRedirects(self.client.post('/accounts/profile/', {'email': 'NEW@Example.test'}), '/accounts/profile/')
        send.assert_not_called()
        account.refresh_from_db()
        self.assertEqual(account.email, 'new@example.test')
        self.assertEqual(account.account_status, 'APPROVED')
        self.assertEqual(self.client.get('/accounts/profile/').status_code, 200)

    def test_duplicate_profile_email_is_rejected_without_overwriting_either_account(self):
        own = User.objects.create_user('member', 'own@example.test', PASSWORD, account_status='APPROVED')
        other = User.objects.create_user('other', 'other@example.test', PASSWORD, account_status='APPROVED')
        self.client.force_login(own)
        self.assertContains(self.client.post('/accounts/profile/', {'email': 'OTHER@example.test'}), 'already in use')
        own.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual((own.email, other.email), ('own@example.test', 'other@example.test'))

    def test_legacy_verification_links_no_longer_work(self):
        for path in ['/accounts/verify/resend/', '/accounts/verify/MTI/old-token/']:
            for method in ['get', 'post']:
                with self.subTest(path=path, method=method):
                    self.assertEqual(getattr(self.client, method)(path, {'email': 'member@example.test'}).status_code, 404)

    def test_registration_pages_keep_email_and_remove_verification_prompts(self):
        self.assertContains(self.client.get('/accounts/register/'), 'name="email"')
        for path in ['/accounts/login/', '/accounts/register/', '/accounts/registered/']:
            response = self.client.get(path)
            self.assertNotContains(response, 'Resend verification')
            self.assertNotContains(response, 'Verify your email')
        self.assertContains(self.client.get('/accounts/registered/'), 'Admin approval')
