from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from threading import Barrier

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections, connections
from django.db.models import Sum
from django.test import TransactionTestCase, override_settings

from accounts.models import User
from vault.models import Folder, VaultFile
from vault.services import upload_file
from .models import WorkspaceSettings


class ConcurrentStorageQuotaTests(TransactionTestCase):
    def test_simultaneous_uploads_cannot_overrun_the_workspace_quota(self):
        WorkspaceSettings.objects.update_or_create(pk=1, defaults={"storage_limit_mib": 1})
        users = [User.objects.create_user(username=name, email=f"{name}@example.test", account_status="APPROVED") for name in ("first", "second")]
        folders = [Folder.objects.create(owner=user, name="Uploads") for user in users]
        barrier = Barrier(2)

        def upload(user, folder):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                try:
                    upload_file(user, SimpleUploadedFile("quota.txt", b"x" * 600000), folder)
                except ValidationError as error:
                    self.assertIn("storage limit", " ".join(error.messages))
                    return "blocked"
                return "uploaded"
            finally:
                connections.close_all()

        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(upload, user, folder) for user, folder in zip(users, folders)]
                outcomes = [future.result(timeout=15) for future in futures]
        self.assertCountEqual(outcomes, ["uploaded", "blocked"])
        self.assertEqual(VaultFile.objects.aggregate(total=Sum("size_bytes"))["total"], 600000)
