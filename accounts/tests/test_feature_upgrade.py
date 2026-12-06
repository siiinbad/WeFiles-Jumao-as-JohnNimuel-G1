from django.contrib.auth.hashers import make_password
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from accounts.avatars import AVATAR_KEYS
from accounts.models import User


class FeatureUpgradeTests(TransactionTestCase):
    def test_existing_accounts_keep_login_and_receive_valid_portraits(self):
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        old = [('accounts', '0003_account_approval')]
        try:
            executor.migrate(old)
            historical = executor.loader.project_state(old).apps.get_model('accounts', 'User')
            account = historical.objects.create(username='upgrade', email='upgrade@example.test', account_status='APPROVED', is_active=True, password=make_password('Upgrade-pass!374'))
            MigrationExecutor(connection).migrate(targets)
            user = User.objects.get(pk=account.pk)
            self.assertFalse(user.email_verification_required)
            self.assertIn(user.avatar_icon, AVATAR_KEYS)
            self.assertTrue(self.client.login(username='upgrade', password='Upgrade-pass!374'))
        finally:
            MigrationExecutor(connection).migrate(targets)
