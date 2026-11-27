import uuid

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from .models import ActivityLog, ChatMessage
from .services import send_message


class GroupChatTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.member = User.objects.create_user(username="member", email="member@example.test", account_status="APPROVED")
        cls.other = User.objects.create_user(username="other", email="other@example.test", account_status="APPROVED")

    def setUp(self):
        self.client.force_login(self.member)

    def test_valid_message_persists_and_is_shared_with_approved_members(self):
        token = uuid.uuid4()
        response = self.client.post(reverse("workspace:chat"), {"body": " Hello group ", "submission_id": token, "sender": self.other.pk})
        message = ChatMessage.objects.get()
        self.assertRedirects(response, reverse("workspace:chat") + f"#message-{message.pk}")
        self.assertEqual((message.sender, message.body), (self.member, "Hello group"))
        self.client.force_login(self.other)
        self.assertContains(self.client.get(reverse("workspace:chat")), "Hello group")
        self.assertTrue(ActivityLog.objects.filter(action="chat", entity_id=str(message.pk), actor=self.member).exists())

    def test_empty_oversized_and_invalid_submission_ids_are_rejected(self):
        for values in ({"body": " \n\t", "submission_id": uuid.uuid4()}, {"body": "x" * 4001, "submission_id": uuid.uuid4()}, {"body": "hello", "submission_id": "bad"}):
            with self.subTest(values=str(values)[:40]):
                self.assertTrue(self.client.post(reverse("workspace:chat"), values).context["form"].errors)
        self.assertFalse(ChatMessage.objects.exists())

    def test_duplicate_post_creates_only_one_message_and_activity(self):
        values = {"body": "one message", "submission_id": uuid.uuid4()}
        self.client.post(reverse("workspace:chat"), values)
        self.client.post(reverse("workspace:chat"), values)
        self.assertEqual(ChatMessage.objects.count(), 1)
        self.assertEqual(ActivityLog.objects.filter(action="chat").count(), 1)
        response = self.client.post(reverse("workspace:chat"), values | {"body": "another message"})
        self.assertContains(response, "Reload before sending again")

    def test_chat_and_updates_require_login_and_approval(self):
        self.client.logout()
        for name in ("chat", "chat_updates"):
            self.assertEqual(self.client.get(reverse("workspace:" + name)).status_code, 302)
        pending = User.objects.create_user(username="pending", email="pending@example.test")
        self.client.force_login(pending)
        self.assertEqual(self.client.post(reverse("workspace:chat"), {"body": "forged", "submission_id": uuid.uuid4()}).status_code, 302)
        with self.assertRaises(PermissionDenied):
            send_message(pending, "forged", uuid.uuid4())

    def test_chat_post_requires_csrf_and_get_never_sends(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.member)
        self.assertContains(client.get(reverse("workspace:chat")), 'name="csrfmiddlewaretoken"')
        self.assertEqual(client.post(reverse("workspace:chat"), {"body": "hello", "submission_id": uuid.uuid4()}).status_code, 403)
        self.client.get(reverse("workspace:chat"), {"body": "hello", "submission_id": uuid.uuid4()})
        self.assertFalse(ChatMessage.objects.exists())

    def test_message_markup_is_escaped_and_updates_are_incremental(self):
        first, _ = send_message(self.member, '<script>alert("x")</script>', uuid.uuid4())
        second, _ = send_message(self.other, "second", uuid.uuid4())
        response = self.client.get(reverse("workspace:chat"))
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, '<script>alert("x")</script>')
        response = self.client.get(reverse("workspace:chat_updates"), {"after": first.pk})
        self.assertEqual([row["id"] for row in response.json()["messages"]], [str(second.pk)])
        self.assertIn("no-store", response["Cache-Control"])
        for cursor in ("bad", "-1", "9999999999999999999999999999"):
            self.assertEqual(self.client.get(reverse("workspace:chat_updates"), {"after": cursor}).status_code, 400)

    def test_history_is_paginated_and_persists_without_file_links(self):
        ChatMessage.objects.bulk_create([ChatMessage(sender=self.member, sender_label="member", body=f"History {n}") for n in range(60)])
        response = self.client.get(reverse("workspace:chat"))
        self.assertEqual(len(response.context["chat_messages"]), 50)
        oldest = response.context["chat_messages"][0]
        earlier = self.client.get(reverse("workspace:chat"), {"before": oldest.pk})
        self.assertEqual(len(earlier.context["chat_messages"]), 10)
        self.assertTrue(earlier.context["historical"])
        self.assertFalse(any(field.name in {"file", "folder", "recipient"} for field in ChatMessage._meta.fields))

    def test_db_rejects_whitespace_oversized_messages_and_duplicate_submission(self):
        for body in ("", " \n\t", "x" * 4001):
            with self.subTest(body=body[:10]), self.assertRaises(IntegrityError), transaction.atomic():
                ChatMessage.objects.create(sender=self.member, sender_label="member", body=body)
        message, _ = send_message(self.member, "valid", uuid.uuid4())
        with self.assertRaises(IntegrityError), transaction.atomic():
            ChatMessage.objects.create(sender=self.member, sender_label="member", body="duplicate", submission_id=message.submission_id)

    def test_sender_rate_limit_blocks_excess_messages(self):
        ChatMessage.objects.bulk_create([ChatMessage(sender=self.member, sender_label="member", body="message") for _ in range(30)])
        with self.assertRaisesMessage(ValidationError, "Please wait"):
            send_message(self.member, "one too many", uuid.uuid4())
