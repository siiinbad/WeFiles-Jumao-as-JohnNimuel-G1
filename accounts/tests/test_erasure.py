from django.core.exceptions import ValidationError
from django.test import TestCase
from accounts.erasure import erase_account
from accounts.models import User
from vault.models import Folder, VaultFile, StorageDeletionJob
from workspace.models import ChatMessage


class AccountErasureTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('erase', 'erase@example.test', 'Erase-pass!374', account_status='APPROVED')
        self.admin = User.objects.create_user('admin', 'admin@example.test', 'Erase-pass!374', account_status='APPROVED', role='admin')

    def test_requires_password_confirmation_and_only_deletes_session_user(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get('/accounts/delete/').status_code, 200)
        self.client.post('/accounts/delete/', {'password': 'wrong', 'confirm': 'on'})
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        folder = Folder.objects.create(owner=self.user, name='Personal')
        file = VaultFile.objects.create(owner=self.user, folder=folder, name='private.txt', blob='objects/erase-test', size_bytes=1)
        ChatMessage.objects.create(sender=self.user, sender_label='erase', body='hello')
        response = self.client.post('/accounts/delete/', {'password': 'Erase-pass!374', 'confirm': 'on', 'user_id': self.admin.pk})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertFalse(VaultFile.objects.filter(pk=file.pk).exists())
        self.assertTrue(StorageDeletionJob.objects.filter(storage_key='objects/erase-test').exists())

    def test_last_admin_is_protected(self):
        with self.assertRaisesMessage(ValidationError, 'another approved Admin'):
            erase_account(self.admin)

    def test_other_members_shared_uploads_survive(self):
        folder = Folder.objects.create(owner=self.user, name='Group', visibility='shared')
        file = VaultFile.objects.create(owner=self.admin, folder=folder, name='keep.txt', blob='objects/keep-test', size_bytes=1)
        erase_account(self.user)
        file.refresh_from_db()
        self.assertEqual(file.folder.owner_id, self.admin.pk)
        self.assertEqual(file.folder.visibility, 'shared')
