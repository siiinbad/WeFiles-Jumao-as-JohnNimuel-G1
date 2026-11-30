from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from accounts.models import User
from .models import Folder, VaultFile
from .services import upload_file


class RequiredFolderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", email="owner@example.test", account_status="APPROVED")
        self.folder = Folder.objects.create(owner=self.user, name="Destination")
        self.client.force_login(self.user)

    def test_upload_form_rejects_a_missing_folder(self):
        response = self.client.post(reverse("vault:upload"), {"file": SimpleUploadedFile("notes.txt", b"data")})
        self.assertContains(response, "This field is required.")
        self.assertFalse(VaultFile.objects.exists())

    def test_service_rejects_root_upload_before_saving_bytes(self):
        with self.assertRaisesMessage(ValidationError, "Choose a folder"):
            upload_file(self.user, SimpleUploadedFile("notes.txt", b"data"))
        self.assertFalse(VaultFile.objects.exists())

    def test_database_rejects_files_without_folders(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            VaultFile.objects.create(owner=self.user, name="notes.txt", blob="objects/not-stored", size_bytes=4)

    def test_file_edit_cannot_remove_the_required_folder(self):
        file = VaultFile.objects.create(owner=self.user, folder=self.folder, name="notes.txt", blob="objects/not-stored", size_bytes=4)
        response = self.client.post(reverse("vault:edit", args=[file.pk]), {"name": file.name, "folder": ""})
        self.assertContains(response, "This field is required.")
        file.refresh_from_db()
        self.assertEqual(file.folder, self.folder)


class LegacyRootFileMigrationTests(TransactionTestCase):
    def test_existing_root_files_keep_their_ids_owners_and_storage_keys(self):
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        old = [("vault", "0001_initial")]
        user = User.objects.create_user(username="legacy", email="legacy@example.test")
        try:
            executor.migrate(old)
            apps = executor.loader.project_state(old).apps
            file = apps.get_model("vault", "VaultFile").objects.create(owner_id=user.pk, name="legacy.txt", blob="objects/legacy", size_bytes=1)
            executor = MigrationExecutor(connection)
            executor.migrate(targets)
            migrated = VaultFile.objects.get(pk=file.pk)
            self.assertEqual(migrated.owner_id, user.pk)
            self.assertEqual(migrated.blob.name, "objects/legacy")
            self.assertEqual(migrated.folder.name, "Imported files")
            self.assertEqual(migrated.folder.owner_id, user.pk)
            self.assertEqual(migrated.folder.visibility, "private")
        finally:
            MigrationExecutor(connection).migrate(targets)
