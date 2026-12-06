from django.test import TestCase
from accounts.models import User
from vault.models import Folder


class FolderPaginationTests(TestCase):
    def test_folders_paginate_independently_and_exclude_other_private_records(self):
        user = User.objects.create_user('pages', 'pages@example.test', account_status='APPROVED')
        other = User.objects.create_user('other', 'other@example.test', account_status='APPROVED')
        Folder.objects.bulk_create([Folder(owner=user, name=f'Folder {i:02}') for i in range(15)])
        Folder.objects.create(owner=other, name='Secret')
        self.client.force_login(user)
        response = self.client.get('/vault/')
        self.assertEqual(len(response.context['folders']), 12)
        self.assertEqual(response.context['folder_page'].paginator.count, 15)
        self.assertEqual(len(self.client.get('/vault/', {'folder_page': 2}).context['folders']), 3)
        self.assertEqual(self.client.get('/vault/', {'folder_page': 'invalid'}).status_code, 200)
