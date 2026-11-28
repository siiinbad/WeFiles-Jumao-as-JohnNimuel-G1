from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from vault.models import Folder, VaultFile
from .models import ActivityLog, WorkspaceSettings
from .services import record_activity


class AdminWorkspaceOverviewTests(TestCase):
    def test_admin_dashboard_integrates_activity_and_storage_controls(self):
        admin = User.objects.create_user(username="admin", email="admin@example.test", role="admin", account_status="APPROVED")
        member = User.objects.create_user(username="member", email="member@example.test", account_status="APPROVED")
        folder = Folder.objects.create(owner=member, name="Private")
        VaultFile.objects.create(owner=member, folder=folder, name="notes.txt", blob="objects/test", size_bytes=512)
        WorkspaceSettings.objects.create(pk=1, storage_limit_mib=1)
        record_activity(member, ActivityLog.Action.UPLOAD, "file", "test-id", "notes.txt")
        self.client.force_login(admin)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertContains(response, "Recent activity")
        self.assertContains(response, reverse("workspace:activity"))
        self.assertContains(response, reverse("workspace:configuration"))
        self.assertEqual(response.context["storage"], {"used": 512, "capacity": 1048576, "remaining": 1048064})

    def test_member_dashboard_does_not_expose_admin_activity_or_private_totals(self):
        member = User.objects.create_user(username="member", email="member@example.test", account_status="APPROVED")
        other = User.objects.create_user(username="other", email="other@example.test", account_status="APPROVED")
        folder = Folder.objects.create(owner=other, name="Other private")
        VaultFile.objects.create(owner=other, folder=folder, name="hidden.txt", blob="objects/test", size_bytes=1000000)
        self.client.force_login(member)
        response = self.client.get(reverse("accounts:member_dashboard"))
        self.assertNotContains(response, reverse("workspace:activity"))
        self.assertNotContains(response, reverse("workspace:configuration"))
        self.assertEqual(response.context["storage_bytes"], 0)
