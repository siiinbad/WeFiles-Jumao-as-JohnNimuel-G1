from django.test import TestCase
from accounts.models import User
from workspace.models import ChatMessage


class ConversationPreviewTests(TestCase):
    def test_dashboard_shows_recent_chat_and_only_approved_member_count(self):
        user = User.objects.create_user('preview', 'preview@example.test', account_status='APPROVED')
        User.objects.create_user('pending', 'pending@example.test')
        ChatMessage.objects.create(sender=user, sender_label=user.username, body='Recent group conversation')
        self.client.force_login(user)
        response = self.client.get('/accounts/dashboard/member/')
        self.assertContains(response, 'Recent group conversation')
        self.assertEqual(response.context['approved_member_count'], 1)
