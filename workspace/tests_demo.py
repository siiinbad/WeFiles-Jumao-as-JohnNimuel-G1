from tempfile import TemporaryDirectory
from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from accounts.models import User
from vault.models import VaultFile, Favorite
from workspace.models import ChatMessage


class DemoTests(TestCase):
    def test_seed_is_local_only_and_idempotent(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            call_command('seed_demo')
        with TemporaryDirectory() as directory, override_settings(DEBUG=True, MEDIA_ROOT=directory):
            import io
            output = io.StringIO()
            call_command('seed_demo', stdout=output)
            password = User.objects.get(username='demo-admin').password
            call_command('seed_demo', stdout=output)
            self.assertEqual(User.objects.count(), 3)
            self.assertEqual(VaultFile.objects.count(), 3)
            self.assertEqual(ChatMessage.objects.count(), 1)
            self.assertEqual(Favorite.objects.count(), 1)
            self.assertEqual(User.objects.get(username='demo-admin').password, password)
