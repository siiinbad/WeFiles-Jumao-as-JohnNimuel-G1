"""Regression tests for stale records and the service authorization boundary."""
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase, override_settings

from accounts.models import User
from .models import Folder, StorageDeletionJob, VaultFile
from .services import delete_file, delete_folder, save_folder, update_file, upload_file


class VaultServiceHardeningTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(account_status=User.AccountStatus.APPROVED, username="owner", email="owner@example.test")
        cls.other = User.objects.create_user(account_status=User.AccountStatus.APPROVED, username="other", email="other@example.test")

    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        storage = override_settings(MEDIA_ROOT=media.name)
        storage.enable()
        self.addCleanup(storage.disable)

    def upload(self):
        return upload_file(self.owner, SimpleUploadedFile("notes.txt", b"private contents"), Folder.objects.get_or_create(owner=self.owner, name="Uploads")[0])

    def test_edit_of_deleted_file_reports_validation_error_without_recreating_it(self):
        file = self.upload()
        VaultFile.objects.filter(pk=file.pk).delete()
        file.name = "stale rename.txt"
        with self.assertRaisesMessage(ValidationError, "already deleted"):
            update_file(self.owner, file)
        self.assertFalse(VaultFile.objects.exists())

    def test_repeated_file_delete_reports_validation_error(self):
        file = self.upload()
        delete_file(self.owner, file)
        with self.assertRaisesMessage(ValidationError, "already deleted"):
            delete_file(self.owner, file)

    def test_edit_of_deleted_folder_cannot_resurrect_it(self):
        folder = Folder.objects.create(owner=self.owner, name="Original")
        Folder.objects.filter(pk=folder.pk).delete()
        folder.name = "Stale rename"
        with self.assertRaisesMessage(ValidationError, "already deleted"):
            save_folder(self.owner, folder)
        self.assertFalse(Folder.objects.exists())

    def test_repeated_folder_delete_reports_validation_error(self):
        folder = Folder.objects.create(owner=self.owner, name="Original")
        delete_folder(self.owner, folder)
        with self.assertRaisesMessage(ValidationError, "already deleted"):
            delete_folder(self.owner, folder)

    def test_file_is_rechecked_after_waiting_for_owner_lock(self):
        from .services import lock_owner

        file = self.upload()
        file.name = "stale rename.txt"

        def competing_delete(user, owner_id):
            VaultFile.objects.filter(pk=file.pk).delete()
            lock_owner(user, owner_id)

        with patch("vault.services.lock_owner", side_effect=competing_delete):
            with self.assertRaisesMessage(ValidationError, "already deleted"):
                update_file(self.owner, file)
        # This injected delete shares the service transaction and rolls back
        # with the error. The submitted rename must not be persisted.
        file.refresh_from_db()
        self.assertEqual(file.name, "notes.txt")

    def test_file_service_ignores_forged_owner_and_preserves_stored_owner(self):
        file = self.upload()
        file.owner = self.other
        file.name = "Renamed.txt"
        update_file(self.owner, file)
        file.refresh_from_db()
        self.assertEqual(file.owner, self.owner)
        self.assertEqual(file.name, "Renamed.txt")

    def test_other_member_cannot_bypass_view_to_call_mutation_services(self):
        file = self.upload()
        folder = Folder.objects.create(owner=self.owner, name="Private")
        for service, item in (
            (update_file, file), (delete_file, file),
            (save_folder, folder), (delete_folder, folder),
        ):
            with self.subTest(service=service.__name__), self.assertRaises(PermissionDenied):
                service(self.other, item)
        self.assertTrue(VaultFile.objects.filter(pk=file.pk).exists())
        self.assertTrue(Folder.objects.filter(pk=folder.pk).exists())

    def test_invalid_metadata_is_rejected_before_writing_upload_bytes(self):
        with patch("django.core.files.storage.FileSystemStorage._save") as store:
            with self.assertRaises(ValidationError):
                upload_file(
                    self.owner, SimpleUploadedFile("notes.txt", b"private contents"),
                    folder=Folder.objects.get_or_create(owner=self.owner, name="Uploads")[0], description="x" * 1001,
                )
        store.assert_not_called()
        self.assertFalse(VaultFile.objects.exists())

    def test_account_cascade_removes_private_bytes_after_commit(self):
        file = self.upload()
        key = file.blob.name
        with self.captureOnCommitCallbacks(execute=True):
            self.owner.delete()
        self.assertFalse(VaultFile.objects.exists())
        self.assertFalse(file.blob.storage.exists(key))
        self.assertFalse(StorageDeletionJob.objects.filter(storage_key=key).exists())

    def test_account_cascade_keeps_retry_job_when_storage_is_unavailable(self):
        file = self.upload()
        key = file.blob.name
        with patch("vault.services.default_storage.delete", side_effect=OSError("offline")):
            with self.captureOnCommitCallbacks(execute=True):
                self.owner.delete()
        self.assertFalse(VaultFile.objects.exists())
        self.assertEqual(StorageDeletionJob.objects.get(storage_key=key).attempts, 1)
        self.assertTrue(file.blob.storage.exists(key))

    def test_rolled_back_delete_keeps_record_and_private_bytes(self):
        file = self.upload()
        key = file.blob.name
        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaisesMessage(ValidationError, "abort"):
                with transaction.atomic():
                    delete_file(self.owner, file)
                    raise ValidationError("abort")
        self.assertTrue(VaultFile.objects.filter(pk=file.pk).exists())
        self.assertTrue(file.blob.storage.exists(key))
        self.assertFalse(StorageDeletionJob.objects.filter(storage_key=key).exists())

    def test_revoked_user_cannot_finish_a_previously_authenticated_mutation(self):
        file = self.upload()
        User.objects.filter(pk=self.owner.pk).update(account_status="INACTIVE", is_active=False, session_version=1)
        for operation in (lambda: update_file(self.owner, file), lambda: delete_file(self.owner, file), lambda: self.upload()):
            with self.subTest(operation=operation), self.assertRaises(PermissionDenied):
                operation()
        self.assertTrue(VaultFile.objects.filter(pk=file.pk).exists())

    def test_demoted_admin_cannot_use_a_stale_request_to_edit_another_account(self):
        file = self.upload()
        admin = User.objects.create_user(username="admin", email="admin@example.test", role="admin", account_status="APPROVED")
        User.objects.filter(pk=admin.pk).update(role="member", session_version=1)
        with self.assertRaises(PermissionDenied):
            update_file(admin, file)
