import csv,io
from django.test import TestCase
from accounts.models import User
from vault.models import Folder,VaultFile


class ExportTests(TestCase):
    def test_export_is_filtered_scoped_and_formula_safe(self):
        user = User.objects.create_user('export', 'export@example.test', account_status='APPROVED')
        other = User.objects.create_user('other', 'other@example.test', account_status='APPROVED')
        own = Folder.objects.create(owner=user, name='Own')
        secret = Folder.objects.create(owner=other, name='Secret')
        VaultFile.objects.create(owner=user, folder=own, name='=SUM(1).txt', description='@formula', blob='objects/export', size_bytes=1)
        VaultFile.objects.create(owner=other, folder=secret, name='private.txt', blob='objects/secret', size_bytes=1)
        self.assertEqual(self.client.get('/vault/export.csv').status_code, 302)
        self.client.force_login(user)
        response = self.client.get('/vault/export.csv', {'q': 'SUM'})
        rows = list(csv.reader(io.StringIO(b''.join(response.streaming_content).decode())))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][0], "'=SUM(1).txt")
        self.assertEqual(rows[1][1], "'@formula")
        self.assertEqual(self.client.get('/vault/export.csv', {'folder': str(secret.pk)}).status_code, 400)
        self.assertEqual(self.client.get('/vault/export.csv', {'sort': 'SQL injection'}).status_code, 400)
