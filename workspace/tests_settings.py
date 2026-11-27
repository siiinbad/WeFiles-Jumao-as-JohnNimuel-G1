from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from vault.models import Folder, VaultFile
from vault.services import upload_file
from .models import ActivityLog, WorkspaceSettings
from .services import change_settings


class WorkspaceSettingsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin", email="admin@example.test", role="admin", account_status="APPROVED")
        self.member = User.objects.create_user(username="member", email="member@example.test", account_status="APPROVED")
        self.folder = Folder.objects.create(owner=self.member, name="Uploads")
        self.client.force_login(self.admin)

    def values(self, **overrides):
        config, _ = WorkspaceSettings.objects.get_or_create(pk=1)
        return {"max_upload_mib": 10, "storage_limit_mib": 100, "version": config.version, "confirm": "on"} | overrides

    def test_admin_limits_persist_and_are_audited(self):
        response = self.client.post(reverse("workspace:configuration"), self.values())
        self.assertRedirects(response, reverse("workspace:configuration"))
        config = WorkspaceSettings.objects.get(pk=1)
        self.assertEqual((config.max_upload_mib, config.storage_limit_mib), (10, 100))
        self.assertTrue(ActivityLog.objects.filter(action="settings", actor=self.admin).exists())

    def test_settings_require_admin_confirmation_and_csrf(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("workspace:configuration")).status_code, 302)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse("workspace:configuration")).status_code, 403)
        self.assertEqual(self.client.post(reverse("workspace:configuration"), self.values()).status_code, 403)
        self.client.force_login(self.admin)
        self.assertTrue(self.client.post(reverse("workspace:configuration"), self.values(confirm="")).context["form"].errors)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(reverse("workspace:configuration"), self.values()).status_code, 403)

    def test_invalid_limits_and_stale_forms_are_rejected(self):
        for changes in ({"max_upload_mib": 0}, {"max_upload_mib": 51}, {"storage_limit_mib": -1}, {"version": -1}):
            with self.subTest(changes=changes):
                self.assertTrue(self.client.post(reverse("workspace:configuration"), self.values(**changes)).context["form"].errors)
        data = self.values()
        self.client.post(reverse("workspace:configuration"), data)
        self.assertContains(self.client.post(reverse("workspace:configuration"), data), "Settings changed")

    def test_model_constraints_reject_bad_limits_and_multiple_settings_rows(self):
        WorkspaceSettings.objects.get_or_create(pk=1)
        for fields in ({"max_upload_mib": 0}, {"max_upload_mib": 51}, {"storage_limit_mib": 0}):
            with self.subTest(fields=fields), self.assertRaises(IntegrityError), transaction.atomic():
                WorkspaceSettings.objects.filter(pk=1).update(**fields)
        with self.assertRaises(IntegrityError), transaction.atomic():
            WorkspaceSettings.objects.create(pk=2)

    def test_service_revalidates_upload_limit_before_writing_bytes(self):
        config, _ = WorkspaceSettings.objects.get_or_create(pk=1)
        config.max_upload_mib = 1
        config.save()
        with patch("django.core.files.storage.FileSystemStorage._save") as save:
            with self.assertRaisesMessage(ValidationError, "configured upload limit"):
                upload_file(self.member, SimpleUploadedFile("large.txt", b"x" * (1024 * 1024 + 1)), self.folder)
        save.assert_not_called()

    def test_quota_cannot_be_set_below_usage_and_blocks_new_uploads(self):
        VaultFile.objects.create(owner=self.member, folder=self.folder, name="existing.txt", blob="objects/test", size_bytes=2 * 1024 * 1024)
        with self.assertRaisesMessage(ValidationError, "lower than"):
            change_settings(self.admin, max_upload_mib=10, storage_limit_mib=1, version=0)
        change_settings(self.admin, max_upload_mib=10, storage_limit_mib=2, version=0)
        with patch("django.core.files.storage.FileSystemStorage._save") as save:
            with self.assertRaisesMessage(ValidationError, "storage limit"):
                upload_file(self.member, SimpleUploadedFile("extra.txt", b"data"), self.folder)
        save.assert_not_called()

    def test_get_never_updates_limits(self):
        config, _ = WorkspaceSettings.objects.get_or_create(pk=1)
        response = self.client.get(reverse("workspace:configuration"), {"max_upload_mib": 1})
        self.assertEqual(response.status_code, 200)
        config.refresh_from_db()
        self.assertEqual(config.max_upload_mib, 50)
