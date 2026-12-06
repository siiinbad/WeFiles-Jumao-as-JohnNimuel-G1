from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from accounts.models import User
from .models import Folder, VaultFile
from .services import upload_file


class StorageKeyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("keys", "keys@example.test", account_status="APPROVED")
        self.folder = Folder.objects.create(owner=self.user, name="Files")

    def test_database_rejects_two_metadata_records_for_one_object(self):
        VaultFile.objects.create(owner=self.user, folder=self.folder, name="first.txt", blob="objects/same", size_bytes=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            VaultFile.objects.create(owner=self.user, folder=self.folder, name="second.txt", blob="objects/same", size_bytes=1)

    def test_database_rejects_blank_storage_keys(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            VaultFile.objects.create(owner=self.user, folder=self.folder, name="blank.txt", blob="", size_bytes=1)

    def test_repeated_original_filenames_get_independent_storage_keys(self):
        first = upload_file(self.user, SimpleUploadedFile("same.txt", b"first"), self.folder)
        second = upload_file(self.user, SimpleUploadedFile("same.txt", b"second"), self.folder)
        self.assertNotEqual(first.blob.name, second.blob.name)
        self.assertEqual(first.original_name, second.original_name)
        with first.blob.open("rb") as stream:
            self.assertEqual(stream.read(), b"first")
        with second.blob.open("rb") as stream:
            self.assertEqual(stream.read(), b"second")


class StorageKeyMigrationTests(TransactionTestCase):
    def test_conflicting_legacy_keys_stop_safely_and_clean_records_keep_their_identity(self):
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        old = [("vault", "0005_favorite")]
        user = User.objects.create_user("legacykeys", "legacykeys@example.test")
        executor.migrate(old)
        apps = executor.loader.project_state(old).apps
        old_files = apps.get_model("vault", "VaultFile").objects
        folder = apps.get_model("vault", "Folder").objects.create(owner_id=user.pk, name="Legacy")
        rows = [old_files.create(owner_id=user.pk, folder_id=folder.pk, name=f"legacy-{n}.txt",
                                 original_name=f"original-{n}.txt", blob=key, size_bytes=1)
                for n, key in enumerate(("objects/legacy-key", "objects/legacy-key", ""))]
        try:
            with self.assertRaisesMessage(RuntimeError, "1 blank keys and 1 duplicate key groups"):
                MigrationExecutor(connection).migrate(targets)
            self.assertEqual(list(old_files.order_by("name").values_list("blob", flat=True)),
                             ["objects/legacy-key", "objects/legacy-key", ""])
        finally:
            # Repair only these fictional test records before restoring the schema.
            for n, row in enumerate(rows[1:], start=1):
                old_files.filter(pk=row.pk).update(blob=f"objects/reviewed-test-{n}")
            MigrationExecutor(connection).migrate(targets)
        file = VaultFile.objects.get(pk=rows[0].pk)
        self.assertEqual((file.owner_id, file.folder_id, file.blob.name, file.original_name),
                         (user.pk, folder.pk, "objects/legacy-key", "original-0.txt"))
