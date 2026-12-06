import uuid

from django.db.models import F
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from .models import ActivityLog, ChatMessage


class DesktopChatWindowTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user('window-member', 'window-member@example.test', account_status='APPROVED')
        self.other = User.objects.create_user('other', 'other@example.test', account_status='APPROVED')
        self.url = reverse('workspace:chat_window')
        self.client.force_login(self.member)

    def payload(self, **values):
        return {'body': 'Hello from the window', 'submission_id': uuid.uuid4()} | values

    def test_window_reads_and_posts_require_login(self):
        self.client.logout()
        for method in ('get', 'post'):
            self.assertEqual(getattr(self.client, method)(self.url, self.payload()).status_code, 302)
        self.assertFalse(ChatMessage.objects.exists())

    def test_unapproved_and_unverified_accounts_cannot_read_or_send(self):
        for state, unverified in [('PENDING', False), ('REJECTED', False), ('INACTIVE', False), ('APPROVED', True)]:
            with self.subTest(state=state, unverified=unverified):
                User.objects.filter(pk=self.member.pk).update(account_status=state, is_active=state == 'APPROVED', email_verification_required=unverified)
                self.member.refresh_from_db()
                self.client.force_login(self.member)
                self.assertEqual(self.client.get(self.url).status_code, 302)
                self.assertEqual(self.client.post(self.url, self.payload()).status_code, 302)
        self.assertFalse(ChatMessage.objects.exists())

    def test_latest_fifty_messages_are_ordered_and_responses_are_private(self):
        ChatMessage.objects.bulk_create([ChatMessage(sender=self.other, sender_label='other', body=f'Message {number}') for number in range(57)])
        response = self.client.get(self.url)
        data = response.json()
        self.assertEqual(len(data['messages']), 50)
        self.assertEqual([data['messages'][index]['body'] for index in (0, -1)], ['Message 7', 'Message 56'])
        self.assertTrue(all(isinstance(message['id'], str) for message in data['messages']))
        uuid.UUID(data['submission_id'])
        self.assertIn('no-store', response['Cache-Control'])

    def test_valid_post_uses_authenticated_sender_and_existing_activity_log(self):
        response = self.client.post(self.url, self.payload(body=' hello ', sender=self.other.pk))
        self.assertEqual(response.status_code, 201)
        message = ChatMessage.objects.get()
        self.assertEqual((message.sender_id, message.body), (self.member.pk, 'hello'))
        self.assertEqual(response.json()['message']['id'], str(message.pk))
        self.assertTrue(ActivityLog.objects.filter(actor=self.member, action='chat', entity_id=str(message.pk)).exists())
        self.assertContains(self.client.get(reverse('workspace:chat')), 'hello')

    def test_invalid_messages_and_tokens_return_form_errors_without_saving(self):
        for values in ({'body': ' \t\n'}, {'body': 'x' * 4001}, {'submission_id': 'invalid'}):
            with self.subTest(values=str(values)[:60]):
                response = self.client.post(self.url, self.payload(**values))
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json()['errors'])
        self.assertFalse(ChatMessage.objects.exists())

    def test_retrying_an_unconfirmed_post_does_not_duplicate_the_message(self):
        values = self.payload()
        self.assertEqual(self.client.post(self.url, values).status_code, 201)
        response = self.client.post(self.url, values)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['created'])
        self.assertEqual(ChatMessage.objects.count(), 1)
        self.assertEqual(ActivityLog.objects.filter(action='chat').count(), 1)
        self.assertEqual(self.client.post(self.url, values | {'body': 'changed replay'}).status_code, 400)

    def test_csrf_is_required_and_same_origin_token_allows_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.member)
        self.assertEqual(client.get(self.url).status_code, 200)
        self.assertEqual(client.post(self.url, self.payload()).status_code, 403)
        token = client.cookies['csrftoken'].value
        self.assertEqual(client.post(self.url, self.payload(), HTTP_X_CSRFTOKEN=token).status_code, 201)
        self.assertEqual(client.post(self.url, self.payload(), HTTP_X_CSRFTOKEN=token, HTTP_ORIGIN='https://outside.example').status_code, 403)

    def test_revoked_session_cannot_use_the_window(self):
        User.objects.filter(pk=self.member.pk).update(session_version=F('session_version') + 1)
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.assertEqual(self.client.post(self.url, self.payload()).status_code, 302)

    def test_widget_is_available_in_workspace_and_full_chat_stays_independent(self):
        self.assertContains(self.client.get(reverse('vault:list')), 'id="floating-chat"')
        self.assertNotContains(self.client.get(reverse('workspace:chat')), 'id="floating-chat"')
        self.client.logout()
        self.assertNotContains(self.client.get('/'), 'id="floating-chat"')

    def test_get_cannot_send_and_other_methods_are_rejected(self):
        self.assertEqual(self.client.get(self.url, self.payload()).status_code, 200)
        for method in ('put', 'patch', 'delete'):
            self.assertEqual(getattr(self.client, method)(self.url, self.payload()).status_code, 405)
        self.assertFalse(ChatMessage.objects.exists())
