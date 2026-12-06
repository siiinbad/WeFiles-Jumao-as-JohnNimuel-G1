from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from workspace.models import ActivityLog


class LogoutConfirmationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('logout-member', 'logout@example.test', account_status='APPROVED')
        self.client.force_login(self.user)
        self.url = reverse('accounts:logout')

    def test_unconfirmed_or_invalid_confirmation_preserves_the_session(self):
        for values in ({}, {'confirm': 'no'}, {'confirm': ''}):
            with self.subTest(values=values):
                response = self.client.post(self.url + '?confirm=yes', values)
                self.assertContains(response, 'Sign out of WeFiles?')
                self.assertContains(response, 'name="confirm" value="yes"')
                self.assertEqual(self.client.session['_auth_user_id'], str(self.user.pk))
                self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 200)
        self.assertFalse(ActivityLog.objects.filter(actor=self.user, action='logout').exists())

    def test_confirmed_post_signs_out_and_records_the_action(self):
        response = self.client.post(self.url, {'confirm': 'yes'})
        self.assertRedirects(response, reverse('accounts:login'))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 302)
        self.assertEqual(ActivityLog.objects.filter(actor=self.user, action='logout').count(), 1)

    def test_confirmation_still_requires_csrf_and_get_cannot_sign_out(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        client.get(reverse('accounts:profile'))
        self.assertEqual(client.get(self.url, {'confirm': 'yes'}).status_code, 405)
        self.assertEqual(client.post(self.url, {'confirm': 'yes'}).status_code, 403)
        token = client.cookies['csrftoken'].value
        page = client.post(self.url, {}, HTTP_X_CSRFTOKEN=token)
        self.assertContains(page, 'name="csrfmiddlewaretoken"')
        self.assertIn('_auth_user_id', client.session)
        self.assertEqual(client.post(self.url, {'confirm': 'yes'}, HTTP_X_CSRFTOKEN=token).status_code, 302)
        self.assertNotIn('_auth_user_id', client.session)
