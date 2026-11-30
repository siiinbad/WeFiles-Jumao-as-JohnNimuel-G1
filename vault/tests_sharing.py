from tempfile import TemporaryDirectory

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from .models import Folder, VaultFile
from .services import save_folder, upload_file


class SharedFolderTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", account_status="APPROVED")
        self.reader = User.objects.create_user(username="reader", email="reader@example.test", account_status="APPROVED")
        self.third = User.objects.create_user(username="third", email="third@example.test", account_status="APPROVED")
        self.shared = Folder.objects.create(owner=self.owner, name="Team", visibility="shared")
        self.private = Folder.objects.create(owner=self.owner, name="Private")
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        storage = override_settings(MEDIA_ROOT=media.name)
        storage.enable()
        self.addCleanup(storage.disable)
        self.file = upload_file(self.owner, SimpleUploadedFile("team.txt", b"group content"), self.shared)
        self.secret = upload_file(self.owner, SimpleUploadedFile("secret.txt", b"private content"), self.private)
        self.client.force_login(self.reader)

    def test_approved_members_can_read_shared_files_but_not_private_files(self):
        listing = self.client.get(reverse("vault:list"))
        self.assertContains(listing, "team.txt")
        self.assertNotContains(listing, "secret.txt")
        self.assertEqual(self.client.get(reverse("vault:folder", args=[self.shared.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("vault:detail", args=[self.file.pk])).status_code, 200)
        response = self.client.get(reverse("vault:download", args=[self.file.pk]))
        self.assertEqual(b"".join(response.streaming_content), b"group content")
        for name, pk in (("folder", self.private.pk), ("detail", self.secret.pk), ("download", self.secret.pk)):
            self.assertEqual(self.client.get(reverse("vault:" + name, args=[pk])).status_code, 404)

    def test_shared_read_access_never_grants_edit_or_delete_access(self):
        for name, pk in (("edit", self.file.pk), ("delete", self.file.pk), ("folder_edit", self.shared.pk), ("folder_delete", self.shared.pk)):
            with self.subTest(route=name):
                url = reverse("vault:" + name, args=[pk])
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {"confirm": "yes", "name": "forged"}).status_code, 404)
        self.assertNotContains(self.client.get(reverse("vault:detail", args=[self.file.pk])), "Edit details")

    def test_member_can_upload_to_a_shared_folder_and_remains_the_uploader(self):
        response = self.client.get(reverse("vault:upload"), {"folder": self.shared.pk})
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse("vault:upload"), {"folder": self.shared.pk, "file": SimpleUploadedFile("reader.txt", b"reader"), "owner": self.owner.pk})
        self.assertEqual(response.status_code, 302)
        uploaded = VaultFile.objects.get(name="reader.txt")
        self.assertEqual((uploaded.owner, uploaded.folder), (self.reader, self.shared))
        self.assertEqual(self.client.get(reverse("vault:edit", args=[uploaded.pk])).status_code, 200)
        self.client.force_login(self.third)
        self.assertEqual(self.client.get(reverse("vault:edit", args=[uploaded.pk])).status_code, 404)

    def test_private_destinations_are_not_offered_to_other_members(self):
        response = self.client.get(reverse("vault:upload"))
        choices = response.context["form"].fields["folder"].queryset
        self.assertIn(self.shared, choices)
        self.assertNotIn(self.private, choices)
        response = self.client.post(reverse("vault:upload"), {"folder": self.private.pk, "file": SimpleUploadedFile("forged.txt", b"data")})
        self.assertContains(response, "Select a valid choice")

    def test_nonempty_folder_cannot_change_sharing(self):
        self.private.visibility = "shared"
        with self.assertRaisesMessage(ValidationError, "Only empty folders"):
            save_folder(self.owner, self.private)
        self.private.refresh_from_db()
        self.assertEqual(self.private.visibility, "private")

    def test_folder_hierarchy_cannot_mix_private_and_shared_scopes(self):
        child = Folder(owner=self.owner, name="Wrong scope", parent=self.shared)
        with self.assertRaisesMessage(ValidationError, "same sharing setting"):
            save_folder(self.owner, child)

    def test_new_folder_defaults_private_and_sharing_requires_an_explicit_choice(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("vault:folder_create"), {"name": "Default private"})
        self.assertEqual(Folder.objects.get(name="Default private").visibility, "private")
        self.client.post(reverse("vault:folder_create"), {"name": "Explicit shared", "visibility": "shared"})
        self.assertEqual(Folder.objects.get(name="Explicit shared").visibility, "shared")

    def test_pending_users_cannot_read_shared_files(self):
        pending = User.objects.create_user(username="pending", email="pending@example.test")
        self.client.force_login(pending)
        self.assertEqual(self.client.get(reverse("vault:download", args=[self.file.pk])).status_code, 302)
