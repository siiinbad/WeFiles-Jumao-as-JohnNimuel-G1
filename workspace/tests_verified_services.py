import uuid
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from accounts.models import User
from vault.models import Folder
from vault.services import save_folder
from workspace.services import send_message


class ApprovalServiceTests(TestCase):
    def test_pending_account_cannot_bypass_views_with_service_calls(self):
        user = User.objects.create_user('pending', 'pending@example.test')
        with self.assertRaises(PermissionDenied):
            save_folder(user, Folder(owner=user, name='Denied'))
        with self.assertRaises(PermissionDenied):
            send_message(user, 'Denied', uuid.uuid4())
