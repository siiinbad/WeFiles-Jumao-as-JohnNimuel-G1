from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import ActivityLog
from .services import record_activity


class ActivityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="auditor", email="auditor@example.test", role="admin", account_status="APPROVED", password="Long-test-password!374")
        cls.member = User.objects.create_user(username="member", email="member@example.test", account_status="APPROVED")

    def test_admin_can_search_and_filter_activity(self):
        self.client.force_login(self.admin)
        entry = record_activity(self.member, ActivityLog.Action.UPLOAD, "file", "private-id", "Research notes")
        response = self.client.get(reverse("workspace:activity"), {"q": "research", "action": "upload"})
        self.assertContains(response, "Research notes")
        self.assertEqual(list(response.context["page_obj"]), [entry])
        self.assertTrue(self.client.get(reverse("workspace:activity"), {"action": "forged"}).context["form"].errors)

    def test_activity_requires_an_approved_admin(self):
        url = reverse("workspace:activity")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_login_and_logout_are_recorded_without_credentials(self):
        self.client.post(reverse("accounts:login"), {"username": "auditor", "password": "Long-test-password!374"})
        self.client.post(reverse("accounts:logout"), {"confirm": "yes"})
        self.assertTrue(ActivityLog.objects.filter(actor=self.admin, action="login").exists())
        self.assertTrue(ActivityLog.objects.filter(actor=self.admin, action="logout").exists())
        self.assertFalse(ActivityLog.objects.filter(description__contains="Long-test-password").exists())

    def test_failed_transaction_does_not_leave_a_false_activity(self):
        try:
            with transaction.atomic():
                record_activity(self.member, ActivityLog.Action.UPLOAD, "file", "rolled-back")
                raise ValueError
        except ValueError:
            pass
        self.assertFalse(ActivityLog.objects.filter(entity_id="rolled-back").exists())

    def test_actor_snapshot_survives_account_deletion(self):
        entry = record_activity(self.member, ActivityLog.Action.PROFILE, "user", self.member.pk)
        self.member.delete()
        entry.refresh_from_db()
        self.assertIsNone(entry.actor_id)
        self.assertEqual(entry.actor_label, "member")

    def test_post_cannot_edit_the_activity_log(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("workspace:activity"), {"action": "forged"}).status_code, 405)
