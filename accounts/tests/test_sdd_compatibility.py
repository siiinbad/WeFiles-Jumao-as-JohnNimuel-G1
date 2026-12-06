"""Keep restored convenience features behind the SDD's account/session rules."""
from datetime import timedelta

from django.contrib.sessions.models import Session
from django.db.models import F
from django.test import Client, TestCase
from django.utils import timezone

from accounts.models import User
from accounts.services import change_account_access
from vault.models import Folder, VaultFile
from workspace.models import ChatMessage, Notification


class SDDCompatibilityTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user('sddmember', 'sddmember@example.test', account_status='APPROVED')
        self.admin = User.objects.create_user('sddadmin', 'sddadmin@example.test', role='admin', account_status='APPROVED')
        folder = Folder.objects.create(owner=self.member, name='Private')
        self.file = VaultFile.objects.create(owner=self.member, folder=folder, name='private.txt', blob='objects/sdd-private', size_bytes=1)
        self.notice = Notification.objects.create(recipient=self.member, kind='test', text='Own notification')
        self.endpoints = [
            ('get', '/accounts/dashboard/member/'),
            ('get', '/accounts/profile/'),
            ('get', '/accounts/delete/'),
            ('get', '/vault/saved/'),
            ('get', '/vault/export.csv'),
            ('get', f'/vault/files/{self.file.pk}/download/'),
            ('get', '/chat/'),
            ('get', '/chat/updates/'),
            ('get', '/notifications/'),
            ('get', '/notifications/unread/'),
            ('post', f'/vault/files/{self.file.pk}/save/'),
            ('post', f'/notifications/{self.notice.pk}/read/'),
            ('post', '/notifications/read-all/'),
        ]

    def assert_access_blocked(self, prepare):
        for method, path in self.endpoints:
            with self.subTest(method=method, path=path):
                self.member.refresh_from_db()
                client = Client()
                client.force_login(self.member)
                prepare(client)
                response = getattr(client, method)(path)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith('/accounts/login/?next='))
        self.notice.refresh_from_db()
        self.assertIsNone(self.notice.read_at)
        self.assertFalse(self.member.saved_files.exists())
        self.assertTrue(VaultFile.objects.filter(pk=self.file.pk).exists())

    def test_expired_sessions_cannot_read_or_mutate_restored_features(self):
        def expire(client):
            Session.objects.filter(session_key=client.session.session_key).update(expire_date=timezone.now() - timedelta(seconds=1))
        self.assert_access_blocked(expire)

    def test_revoked_sessions_cannot_read_or_mutate_restored_features(self):
        def revoke(client):
            User.objects.filter(pk=self.member.pk).update(session_version=F('session_version') + 1)
        self.assert_access_blocked(revoke)

    def test_unapproved_and_unverified_accounts_cannot_use_restored_features(self):
        for status, unverified in [('PENDING', False), ('REJECTED', False), ('INACTIVE', False), ('APPROVED', True)]:
            with self.subTest(status=status, unverified=unverified):
                User.objects.filter(pk=self.member.pk).update(
                    account_status=status, is_active=status == 'APPROVED',
                    email_verification_required=unverified, email_verified_at=None,
                )
                self.assert_access_blocked(lambda client: None)

    def test_admin_deactivation_revokes_access_and_keeps_chat_attribution_and_files(self):
        message = ChatMessage.objects.create(sender=self.member, sender_label=self.member.username, body='Group history remains')
        self.client.force_login(self.member)
        change_account_access(self.admin, self.member.pk, role='member', account_status='INACTIVE', version=self.member.session_version)
        self.assertEqual(self.client.get('/chat/').status_code, 302)
        self.assertEqual(ChatMessage.objects.get(pk=message.pk).sender_id, self.member.pk)
        self.assertTrue(VaultFile.objects.filter(pk=self.file.pk, owner=self.member).exists())
        self.client.force_login(self.admin)
        self.assertContains(self.client.get('/chat/'), 'Group history remains')
