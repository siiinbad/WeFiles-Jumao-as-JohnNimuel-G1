from django.test import TestCase, Client
from accounts.models import User
from vault.models import Favorite, Folder, VaultFile


class FavoriteTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('save', 'save@example.test', account_status='APPROVED')
        other = User.objects.create_user('other', 'other@example.test', account_status='APPROVED')
        folder = Folder.objects.create(owner=other, name='Shared', visibility='shared')
        self.file = VaultFile.objects.create(owner=other, folder=folder, name='saved.txt', blob='objects/saved', size_bytes=1)
        self.url = f'/vault/files/{self.file.pk}/save/'
        self.client.force_login(self.user)

    def test_save_is_idempotent_user_scoped_and_post_only(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        for _ in range(2): self.client.post(self.url, {'is_saved': '1'})
        self.assertEqual(Favorite.objects.filter(user=self.user).count(), 1)
        self.assertContains(self.client.get('/vault/saved/'), 'saved.txt')
        self.client.post(self.url, {'is_saved': '0'})
        self.assertEqual(Favorite.objects.count(), 0)

    def test_saved_file_stops_being_visible_when_access_is_revoked(self):
        self.client.post(self.url, {'is_saved': '1'})
        Folder.objects.filter(pk=self.file.folder_id).update(visibility='private')
        self.assertNotContains(self.client.get('/vault/saved/'), 'saved.txt')
        self.assertEqual(self.client.post(self.url, {'is_saved': '1'}).status_code, 404)

    def test_requires_login_and_csrf(self):
        self.assertEqual(Client().post(self.url, {'is_saved': '1'}).status_code, 302)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url, {'is_saved': '1'}).status_code, 403)
