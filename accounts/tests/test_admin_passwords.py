from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from accounts.services import change_account_password
from workspace.models import ActivityLog

OLD_PASSWORD = 'Old-account-pass!374'
ADMIN_PASSWORD = 'Admin-current-pass!537'
NEW_PASSWORD = 'New-account-pass!824'


class AdminPasswordTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user('manager', 'manager@example.test', ADMIN_PASSWORD, role='admin', account_status='APPROVED')
        cls.member = User.objects.create_user('member', 'member@example.test', OLD_PASSWORD, account_status='APPROVED')
        cls.other = User.objects.create_user('other', 'other@example.test', OLD_PASSWORD, account_status='APPROVED')

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse('accounts:account_password', args=[self.member.pk])

    def payload(self, account=None, **changes):
        account = account or self.member
        account.refresh_from_db()
        return {
            'new_password1': NEW_PASSWORD, 'new_password2': NEW_PASSWORD,
            'admin_password': ADMIN_PASSWORD, 'confirm': 'on',
            'version': account.session_version, **changes,
        }

    def assert_password_unchanged(self):
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password(OLD_PASSWORD))
        self.assertEqual(self.member.session_version, 0)
        self.assertFalse(ActivityLog.objects.filter(action='account').exists())

    def test_admin_can_set_a_valid_password_without_sending_email_or_changing_access(self):
        with patch('django.core.mail.send_mail') as send:
            response = self.client.post(self.url, self.payload(role='admin', is_staff='on', email='forged@example.test'), follow=True)
        self.assertContains(response, 'Password changed for member.')
        send.assert_not_called()
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password(NEW_PASSWORD))
        self.assertFalse(self.member.check_password(OLD_PASSWORD))
        self.assertNotEqual(self.member.password, NEW_PASSWORD)
        self.assertEqual((self.member.email, self.member.role, self.member.account_status, self.member.is_active), ('member@example.test', 'member', 'APPROVED', True))
        self.assertTrue(Client().login(username=self.member.email, password=NEW_PASSWORD))

    def test_passwords_are_not_echoed_in_html_or_activity_history(self):
        response = self.client.post(self.url, self.payload(), follow=True)
        entry = ActivityLog.objects.get(action='account')
        self.assertEqual((entry.actor_id, entry.entity_id), (self.admin.pk, str(self.member.pk)))
        self.assertIn('Password changed for member', entry.description)
        for password in [OLD_PASSWORD, NEW_PASSWORD, ADMIN_PASSWORD]:
            self.assertNotContains(response, password)
            self.assertNotIn(password, entry.description)

    def test_anonymous_requests_require_login(self):
        client = Client()
        for method in ['get', 'post']:
            response = getattr(client, method)(self.url, self.payload() if method == 'post' else {})
            self.assertRedirects(response, '/accounts/login/?next=' + self.url, fetch_redirect_response=False)
        self.assert_password_unchanged()

    def test_members_cannot_change_their_own_or_another_accounts_password(self):
        self.client.force_login(self.member)
        for account in [self.member, self.other, self.admin]:
            for method in ['get', 'post']:
                with self.subTest(account=account.pk, method=method):
                    path = reverse('accounts:account_password', args=[account.pk])
                    self.assertEqual(getattr(self.client, method)(path, self.payload(account)).status_code, 403)
        self.assert_password_unchanged()
        self.other.refresh_from_db()
        self.assertTrue(self.other.check_password(OLD_PASSWORD))

    def test_unapproved_admin_sessions_cannot_open_or_submit_the_form(self):
        for state in ['PENDING', 'REJECTED', 'INACTIVE']:
            User.objects.filter(pk=self.admin.pk).update(account_status=state, is_active=False)
            self.admin.refresh_from_db()
            self.client.force_login(self.admin)
            for method in ['get', 'post']:
                self.assertEqual(getattr(self.client, method)(self.url, self.payload()).status_code, 302)
        self.assert_password_unchanged()

    def test_invalid_passwords_and_missing_confirmation_do_not_save(self):
        for changes, field in [
            ({'new_password2': 'Mismatch-pass!426'}, 'new_password2'),
            ({'new_password1': '123', 'new_password2': '123'}, 'new_password2'),
            ({'new_password1': '', 'new_password2': ''}, 'new_password1'),
            ({'admin_password': 'wrong-password'}, 'admin_password'),
            ({'confirm': ''}, 'confirm'),
            ({'version': 'invalid'}, 'version'),
        ]:
            with self.subTest(field=field, changes=changes):
                response = self.client.post(self.url, self.payload(**changes))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context['form'].errors)
                self.assert_password_unchanged()

    def test_same_password_is_rejected(self):
        self.assertContains(self.client.post(self.url, self.payload(new_password1=OLD_PASSWORD, new_password2=OLD_PASSWORD)), 'Choose a password different')
        self.assert_password_unchanged()

    def test_unknown_and_invalid_ids_return_custom_404(self):
        for path in ['/accounts/manage/999999999/password/', '/accounts/manage/invalid/password/']:
            for method in ['get', 'post']:
                response = getattr(self.client, method)(path, self.payload())
                self.assertContains(response, 'This page could not be found.', status_code=404)
        self.assert_password_unchanged()

    def test_get_and_unsupported_methods_cannot_change_password(self):
        self.assertEqual(self.client.get(self.url, self.payload()).status_code, 200)
        for method in ['put', 'patch', 'delete']:
            self.assertEqual(getattr(self.client, method)(self.url, self.payload()).status_code, 405)
        self.assert_password_unchanged()

    def test_post_requires_csrf_and_accepts_a_valid_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(self.url, self.payload()).status_code, 403)
        self.assert_password_unchanged()
        self.assertContains(client.get(self.url), 'csrfmiddlewaretoken')
        token = client.cookies['csrftoken'].value
        self.assertEqual(client.post(self.url, self.payload(), HTTP_X_CSRFTOKEN=token).status_code, 302)

    def test_previous_member_sessions_are_revoked_after_a_reset(self):
        devices = [Client(), Client()]
        for client in devices:
            client.force_login(self.member)
            self.assertEqual(client.get('/accounts/profile/').status_code, 200)
        self.client.post(self.url, self.payload())
        for client in devices:
            self.assertEqual(client.get('/accounts/profile/').status_code, 302)
        self.assertEqual(self.client.get('/accounts/manage/').status_code, 200)

    def test_admin_self_change_keeps_current_session_and_revokes_other_devices(self):
        second_device = Client()
        second_device.force_login(self.admin)
        path = reverse('accounts:account_password', args=[self.admin.pk])
        self.assertRedirects(self.client.post(path, self.payload(self.admin)), path)
        self.assertEqual(self.client.get('/accounts/profile/').status_code, 200)
        self.assertEqual(second_device.get('/accounts/profile/').status_code, 302)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(NEW_PASSWORD))

    def test_resetting_a_pending_account_does_not_approve_it(self):
        self.member.account_status, self.member.is_active = 'PENDING', False
        self.member.save(update_fields=['account_status', 'is_active'])
        self.assertEqual(self.client.post(self.url, self.payload()).status_code, 302)
        self.member.refresh_from_db()
        self.assertEqual((self.member.account_status, self.member.is_active), ('PENDING', False))
        self.assertFalse(Client().login(username=self.member.username, password=NEW_PASSWORD))

    def test_stale_form_or_repeated_post_cannot_reset_again(self):
        data = self.payload()
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        replay = data | {'new_password1': 'Another-new-pass!762', 'new_password2': 'Another-new-pass!762'}
        self.assertContains(self.client.post(self.url, replay), 'changed while you were reviewing')
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password(NEW_PASSWORD))
        self.assertEqual(ActivityLog.objects.filter(action='account').count(), 1)

    def test_maintenance_accounts_are_protected(self):
        maintenance = User.objects.create_superuser('operator', 'operator@example.test', OLD_PASSWORD)
        path = reverse('accounts:account_password', args=[maintenance.pk])
        for method in ['get', 'post']:
            self.assertEqual(getattr(self.client, method)(path, self.payload(maintenance)).status_code, 403)
        maintenance.refresh_from_db()
        self.assertTrue(maintenance.check_password(OLD_PASSWORD))
        self.assertFalse(ActivityLog.objects.filter(action='account').exists())

    def test_service_rechecks_role_and_session_after_request_authentication(self):
        for changes in [{'role': 'member'}, {'session_version': 1}, {'account_status': 'INACTIVE', 'is_active': False}]:
            with self.subTest(changes=changes):
                User.objects.filter(pk=self.admin.pk).update(**changes)
                with self.assertRaises(PermissionDenied):
                    change_account_password(self.admin, self.member.pk, password=NEW_PASSWORD, admin_password=ADMIN_PASSWORD, version=0)
                User.objects.filter(pk=self.admin.pk).update(role='admin', session_version=0, account_status='APPROVED', is_active=True)
        self.assert_password_unchanged()

    def test_service_rechecks_current_admin_password_and_new_password_rules(self):
        for password, current in [(NEW_PASSWORD, 'wrong'), ('123', ADMIN_PASSWORD)]:
            with self.subTest(password=password):
                with self.assertRaises(ValidationError):
                    change_account_password(self.admin, self.member.pk, password=password, admin_password=current, version=0)
        self.assert_password_unchanged()

    def test_audit_failure_rolls_back_password_and_session_changes(self):
        with patch('accounts.services.record_activity', side_effect=RuntimeError('test audit outage')):
            with self.assertRaises(RuntimeError):
                change_account_password(self.admin, self.member.pk, password=NEW_PASSWORD, admin_password=ADMIN_PASSWORD, version=0)
        self.assert_password_unchanged()

    def test_old_self_service_password_links_are_removed(self):
        for path in ['/accounts/password/reset/', '/accounts/password/reset/sent/', '/accounts/password/reset/MTI/old-token/', '/accounts/password/reset/complete/', '/accounts/password/change/', '/accounts/password/change/done/']:
            for client in [self.client, Client()]:
                for method in ['get', 'post']:
                    self.assertEqual(getattr(client, method)(path, self.payload()).status_code, 404)
        self.assert_password_unchanged()

    def test_contact_email_and_role_specific_password_help_are_visible(self):
        self.assertContains(self.client.get(self.url), 'member@example.test')
        self.assertContains(self.client.get('/accounts/manage/'), self.url)
        self.assertContains(self.client.get(reverse('accounts:account_access', args=[self.member.pk])), self.url)
        self.client.force_login(self.member)
        response = self.client.get('/accounts/profile/')
        self.assertContains(response, 'For password changes, contact your workspace Admin.')
        self.assertNotContains(response, self.url)
        self.assertContains(Client().get('/accounts/login/'), 'Forgot your password? Contact your workspace Admin.')

    def test_password_changes_are_rate_limited(self):
        for _ in range(10):
            self.assertEqual(self.client.post(self.url, self.payload(admin_password='wrong')).status_code, 200)
        response = self.client.post(self.url, self.payload())
        self.assertEqual(response.status_code, 429)
        self.assertIn('Retry-After', response)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assert_password_unchanged()
