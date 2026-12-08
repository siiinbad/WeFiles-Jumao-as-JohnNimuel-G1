from unittest.mock import patch

from django.contrib.messages import get_messages
from django.test import Client, SimpleTestCase, override_settings

from accounts.models import User
from accounts.verification import send_verification, verification_delivery_hint


@override_settings(
    SITE_URL="https://we-files.onrender.com",
    DEFAULT_FROM_EMAIL="WeFiles <sender@example.test>",
    EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
)
class VerificationDeliveryTests(SimpleTestCase):
    def setUp(self):
        self.user = User(pk=42, username="crew", email="crew@example.test", email_verification_required=True)

    def test_accepted_message_contains_the_public_confirmation_link(self):
        with patch("accounts.verification.send_mail", return_value=1) as send:
            self.assertTrue(send_verification(self.user))
        args, kwargs = send.call_args
        self.assertIn("https://we-files.onrender.com/accounts/verify/", args[1])
        self.assertEqual(args[3], [self.user.email])
        self.assertFalse(kwargs["fail_silently"])

    def test_email_change_sends_to_pending_address(self):
        self.user.pending_email = "new@example.test"
        with patch("accounts.verification.send_mail", return_value=1) as send:
            self.assertTrue(send_verification(self.user))
        self.assertEqual(send.call_args.args[3], [self.user.pending_email])
        self.assertEqual(self.user.email, "crew@example.test")

    def test_zero_messages_is_not_reported_as_success(self):
        with patch("accounts.verification.send_mail", return_value=0), self.assertLogs("accounts.verification", level="WARNING"):
            self.assertFalse(send_verification(self.user))

    def test_failure_logs_type_without_sensitive_provider_response(self):
        with patch("accounts.verification.send_mail", side_effect=TimeoutError("secret-provider-response")):
            with self.assertLogs("accounts.verification", level="WARNING") as captured:
                self.assertFalse(send_verification(self.user))
        logs = " ".join(captured.output)
        self.assertIn("TimeoutError", logs)
        self.assertNotIn("secret-provider-response", logs)
        self.assertNotIn(self.user.email, logs)
        self.assertNotIn("/accounts/verify/", logs)

    @override_settings(DEBUG=True, EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend")
    def test_local_console_hint_points_to_the_terminal(self):
        self.assertIn("Django terminal", verification_delivery_hint())
        self.assertNotIn("inbox", verification_delivery_hint())

    @override_settings(DEBUG=True)
    def test_local_smtp_hint_points_to_the_inbox(self):
        self.assertIn("inbox", verification_delivery_hint())

    @override_settings(DEBUG=False, EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend")
    def test_production_does_not_show_development_terminal_instructions(self):
        self.assertNotIn("Django terminal", verification_delivery_hint())

    def resend(self, user):
        with patch("workspace.throttling.consume_limit", return_value=True), \
             patch("accounts.verification.User.objects.filter") as query, \
             patch("accounts.verification.send_verification", return_value=False) as send:
            query.return_value.first.return_value = user
            response = Client().post("/accounts/verify/resend/", {"email": "crew@example.test"})
        return response, [str(m) for m in get_messages(response.wsgi_request)], send

    def test_resend_failure_and_unknown_account_keep_the_same_neutral_response(self):
        known, known_messages, send = self.resend(self.user)
        unknown, unknown_messages, unknown_send = self.resend(None)
        self.assertEqual(known.status_code, 302)
        self.assertEqual(known.url, unknown.url)
        self.assertEqual(known_messages, unknown_messages)
        self.assertNotIn("has been sent", " ".join(known_messages))
        send.assert_called_once_with(self.user)
        unknown_send.assert_not_called()

    def test_already_verified_account_does_not_trigger_delivery(self):
        self.user.email_verification_required = False
        _, _, send = self.resend(self.user)
        send.assert_not_called()

    @override_settings(DEBUG=True, EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend")
    def test_resend_console_message_explains_where_the_link_appears(self):
        _, notices, _ = self.resend(None)
        self.assertIn("Django terminal", " ".join(notices))
