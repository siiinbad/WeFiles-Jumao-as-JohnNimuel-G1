from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .models import Folder, VaultFile


class FileFilteringTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="owner", email="owner@example.test", account_status="APPROVED")
        cls.other = User.objects.create_user(username="other", email="other@example.test", account_status="APPROVED")
        cls.hidden = User.objects.create_user(username="hidden", email="hidden@example.test", account_status="APPROVED")
        cls.own = Folder.objects.create(owner=cls.owner, name="Private")
        cls.shared = Folder.objects.create(owner=cls.other, name="Team", visibility="shared")
        cls.secret_folder = Folder.objects.create(owner=cls.hidden, name="Secret")
        cls.text = VaultFile.objects.create(owner=cls.owner, folder=cls.own, name="Z notes", original_name="original-notes.txt", blob="objects/test", size_bytes=20)
        cls.image = VaultFile.objects.create(owner=cls.other, folder=cls.shared, name="A photo", original_name="photo.png", blob="objects/test-image", size_bytes=30)
        cls.secret = VaultFile.objects.create(owner=cls.hidden, folder=cls.secret_folder, name="secret.pdf", blob="objects/test-secret", size_bytes=10)

    def setUp(self):
        self.client.force_login(self.owner)

    def results(self, **values):
        response = self.client.get(reverse("vault:list"), values)
        self.assertEqual(response.status_code, 200)
        return list(response.context["files"])

    def test_filters_match_original_type_uploader_and_access(self):
        self.assertEqual(self.results(file_type="image"), [self.image])
        self.assertEqual(self.results(owner=self.other.pk), [self.image])
        self.assertEqual(self.results(access="private"), [self.text])
        self.assertEqual(self.results(access="shared"), [self.image])
        self.assertEqual(self.results(access="mine"), [self.text])

    def test_original_name_is_searchable_after_rename(self):
        self.assertEqual(self.results(q=" original-notes "), [self.text])

    def test_sorting_is_deterministic(self):
        self.assertEqual(self.results(sort="name"), [self.image, self.text])
        self.assertEqual(self.results(sort="size"), [self.image, self.text])
        self.assertEqual(self.results(sort="oldest"), [self.text, self.image])

    def test_invalid_and_inaccessible_filter_values_show_validation(self):
        for values in ({"file_type": "forged"}, {"sort": "raw-sql"}, {"owner": self.hidden.pk}, {"owner": "999999999999999999999999"}, {"q": "x" * 101}):
            with self.subTest(values=values):
                response = self.client.get(reverse("vault:list"), values)
                self.assertTrue(response.context["filter_form"].errors)
                self.assertEqual(list(response.context["files"]), [])
                self.assertNotContains(response, "secret.pdf")

    def test_file_lists_are_paginated_with_filters_preserved(self):
        for number in range(30):
            VaultFile.objects.create(owner=self.owner, folder=self.own, name=f"extra-{number}.txt", blob=f"objects/test-extra-{number}", size_bytes=1)
        response = self.client.get(reverse("vault:list"), {"file_type": "text", "page": 1})
        self.assertEqual(len(response.context["files"]), 25)
        self.assertContains(response, "file_type=text")
        self.assertTrue(response.context["page_obj"].has_next())
        for page in ("invalid", "-1", "99999999999999999999999999999999999"):
            self.assertEqual(self.client.get(reverse("vault:list"), {"page": page}).status_code, 200)
