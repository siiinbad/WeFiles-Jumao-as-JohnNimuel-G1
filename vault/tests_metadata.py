from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from .models import Folder, VaultFile
from .services import upload_file


class OriginalMetadataTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", email="owner@example.test", account_status="APPROVED")
        self.folder = Folder.objects.create(owner=self.user, name="Uploads")
        self.media = TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        storage = override_settings(MEDIA_ROOT=self.media.name)
        storage.enable()
        self.addCleanup(storage.disable)
        self.client.force_login(self.user)

    def test_rename_keeps_original_name_type_key_and_size(self):
        file = upload_file(self.user, SimpleUploadedFile("original.txt", b"hello", content_type="text/plain"), self.folder)
        key = file.blob.name
        response = self.client.post(reverse("vault:edit", args=[file.pk]), {
            "name": "renamed.pdf", "folder": self.folder.pk, "original_name": "forged.html", "content_type": "text/html",
        })
        self.assertEqual(response.status_code, 302)
        file.refresh_from_db()
        self.assertEqual((file.name, file.original_name, file.content_type, file.size_bytes, file.blob.name), ("renamed.pdf", "original.txt", "text/plain", 5, key))
        self.assertEqual(file.extension, "TXT")

    def test_upload_without_a_mime_type_gets_safe_metadata_default(self):
        upload = SimpleUploadedFile("unknown.bin", b"data")
        upload.content_type = None
        file = upload_file(self.user, upload, self.folder)
        self.assertEqual(file.content_type, "application/octet-stream")

    def test_database_rejects_empty_original_name_and_mime(self):
        file = VaultFile.objects.create(owner=self.user, folder=self.folder, name="notes.txt", blob="objects/test", size_bytes=1)
        for field in ("original_name", "content_type"):
            with self.subTest(field=field), self.assertRaises(IntegrityError), transaction.atomic():
                VaultFile.objects.filter(pk=file.pk).update(**{field: ""})
