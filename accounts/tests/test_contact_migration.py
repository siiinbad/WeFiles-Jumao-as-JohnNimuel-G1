from django.contrib.auth.hashers import make_password
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from accounts.models import User


class ContactEmailMigrationTests(TransactionTestCase):
    def test_approved_unverified_accounts_keep_credentials_and_pending_accounts_stay_blocked(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        previous = [('accounts', '0005_user_avatar_icon_user_display_name_and_more')]
        try:
            executor.migrate(previous)
            historical = executor.loader.project_state(previous).apps.get_model('accounts', 'User')
            password = make_password('Migration-contact-pass!374')
            approved = historical.objects.create(
                username='approved', email='approved@example.test', password=password,
                account_status='APPROVED', is_active=True, email_verification_required=True,
                pending_email='unconfirmed@example.test', session_version=3,
            )
            historical.objects.create(
                username='pending', email='pending@example.test', password=password,
                account_status='PENDING', is_active=False, email_verification_required=True,
            )
            MigrationExecutor(connection).migrate(latest)
            account = User.objects.get(pk=approved.pk)
            self.assertEqual((account.email, account.password, account.session_version), ('approved@example.test', password, 3))
            self.assertTrue(self.client.login(username='approved', password='Migration-contact-pass!374'))
            self.assertFalse(self.client.login(username='pending', password='Migration-contact-pass!374'))
            self.assertTrue(User.objects.filter(username='pending', account_status='PENDING', is_active=False).exists())
        finally:
            MigrationExecutor(connection).migrate(latest)
