from django.core.exceptions import ValidationError
from django.test import TestCase
from accounts.models import User
from accounts.services import change_account_access


class SelfRoleTests(TestCase):
    def test_self_demotion_requires_another_approved_admin(self):
        admin = User.objects.create_user('first', 'first@example.test', 'Admin-pass!374', role='admin', account_status='APPROVED')
        with self.assertRaisesMessage(ValidationError, 'must remain'):
            change_account_access(admin, admin.pk, role='member', account_status='APPROVED', version=0)
        User.objects.create_user('second', 'second@example.test', 'Admin-pass!374', role='admin', account_status='APPROVED')
        self.client.force_login(admin)
        response = self.client.post(f'/accounts/manage/{admin.pk}/', {'role': 'member', 'account_status': 'APPROVED', 'version': 0, 'confirm': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get('/accounts/dashboard/member/').status_code, 200)
        admin.refresh_from_db()
        self.assertEqual(admin.role, 'member')
