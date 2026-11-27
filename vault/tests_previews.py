from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from .models import Folder
from .services import upload_file


class PreviewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", account_status="APPROVED")
        self.other = User.objects.create_user(username="other", email="other@example.test", account_status="APPROVED")
        self.folder = Folder.objects.create(owner=self.owner, name="Private")
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        storage = override_settings(MEDIA_ROOT=media.name)
        storage.enable()
        self.addCleanup(storage.disable)
        self.client.force_login(self.owner)

    def upload(self, name, data, mime="application/octet-stream"):
        return upload_file(self.owner, SimpleUploadedFile(name, data, content_type=mime), self.folder)

    def test_text_is_escaped_and_never_executes_markup(self):
        file = self.upload("notes.txt", b'<script>alert("x")</script>')
        response = self.client.get(reverse("vault:preview", args=[file.pk]))
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, '<script>alert("x")</script>')
        self.assertIn("no-store", response["Cache-Control"])

    def test_verified_image_uses_detected_mime_and_private_response(self):
        stream = BytesIO()
        Image.new("RGB", (8, 8), "green").save(stream, format="PNG")
        file = self.upload("photo.png", stream.getvalue(), "text/html")
        self.assertContains(self.client.get(reverse("vault:preview", args=[file.pk])), "file-preview-image")
        response = self.client.get(reverse("vault:preview_content", args=[file.pk]))
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("sandbox", response["Content-Security-Policy"])
        self.assertEqual(b"".join(response.streaming_content), stream.getvalue())

    def test_forged_image_and_svg_are_not_served_inline(self):
        for name in ("fake.png", "active.svg"):
            file = self.upload(name, b'<svg onload="alert(1)"></svg>', "image/png")
            self.assertContains(self.client.get(reverse("vault:preview", args=[file.pk])), "Preview unavailable")
            self.assertEqual(self.client.get(reverse("vault:preview_content", args=[file.pk])).status_code, 404)

    def test_preview_is_bounded_and_renames_cannot_change_the_interpreter(self):
        file = self.upload("notes.txt", b"x" * (65536 + 20))
        file.name = "renamed.png"
        file.save(update_fields=["name"])
        response = self.client.get(reverse("vault:preview", args=[file.pk]))
        self.assertTrue(response.context["truncated"])
        self.assertEqual(len(response.context["text"]), 65536)
        self.assertEqual(response.context["kind"], "text")

    def test_preview_requires_login_and_blocks_cross_owner_private_records(self):
        file = self.upload("notes.txt", b"private")
        for name in ("preview", "preview_content"):
            url = reverse("vault:" + name, args=[file.pk])
            self.client.logout()
            self.assertEqual(self.client.get(url).status_code, 302)
            self.client.force_login(self.other)
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_missing_storage_object_returns_a_safe_404(self):
        file = self.upload("notes.txt", b"data")
        file.blob.storage.delete(file.blob.name)
        self.assertEqual(self.client.get(reverse("vault:preview", args=[file.pk])).status_code, 404)
