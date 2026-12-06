from django.test import TestCase
from accounts.models import User


class MemberFilterTests(TestCase):
    def test_admin_can_filter_members_without_exposing_list_to_members(self):
        admin = User.objects.create_user('admin', 'admin@example.test', role='admin', account_status='APPROVED')
        member = User.objects.create_user('member', 'member@example.test')
        self.client.force_login(admin)
        response = self.client.get('/accounts/manage/', {'q': 'MEMBER', 'status': 'PENDING'})
        self.assertEqual(list(response.context['page_obj']), [member])
        self.assertEqual(self.client.get('/accounts/manage/', {'status': 'unknown'}).context['page_obj'].paginator.count, 0)
