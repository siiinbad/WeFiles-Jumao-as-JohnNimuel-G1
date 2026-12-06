from django.test import TestCase, Client
from accounts.models import User
from workspace.models import Notification
from workspace.notifications import notify


class NotificationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('notify', 'notify@example.test', account_status='APPROVED')
        self.other = User.objects.create_user('other', 'other@example.test', account_status='APPROVED')
        self.item = notify(self.user, 'membership', 'Your account update', '/accounts/profile/')
        self.secret = notify(self.other, 'membership', 'Other private update')
        self.client.force_login(self.user)

    def test_notifications_are_recipient_scoped_and_reads_are_post_only(self):
        response = self.client.get('/notifications/')
        self.assertContains(response, 'Your account update')
        self.assertNotContains(response, 'Other private update')
        self.assertEqual(self.client.get('/notifications/unread/').json()['unread'], 1)
        self.assertEqual(self.client.get(f'/notifications/{self.item.pk}/read/').status_code, 405)
        self.assertEqual(self.client.post(f'/notifications/{self.secret.pk}/read/').status_code, 404)
        self.client.post(f'/notifications/{self.item.pk}/read/')
        self.assertEqual(self.client.get('/notifications/unread/').json()['unread'], 0)
        self.secret.refresh_from_db()
        self.assertIsNone(self.secret.read_at)

    def test_bulk_read_is_scoped_and_requires_csrf(self):
        secure = Client(enforce_csrf_checks=True); secure.force_login(self.user)
        self.assertEqual(secure.post('/notifications/read-all/').status_code, 403)
        self.client.post('/notifications/read-all/')
        self.secret.refresh_from_db(); self.assertIsNone(self.secret.read_at)
        self.assertEqual(Client().get('/notifications/').status_code, 302)

    def test_external_destinations_are_rejected(self):
        for destination in ['https://evil.test/', '//evil.test', '/\\evil.test']:
            with self.assertRaises(ValueError): notify(self.user, 'test', 'Unsafe', destination)

    def test_registration_notifies_only_admins(self):
        admin = User.objects.create_user('admin', 'admin@example.test', role='admin', account_status='APPROVED')
        self.client.logout()
        self.client.post('/accounts/register/', {'username': 'new', 'email': 'new@example.test', 'password1': 'New-pass!374', 'password2': 'New-pass!374'})
        self.assertEqual(Notification.objects.filter(recipient=admin, kind='registration').count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.user, kind='registration').count(), 0)
