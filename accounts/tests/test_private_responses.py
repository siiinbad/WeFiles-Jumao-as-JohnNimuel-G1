from types import SimpleNamespace

from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from accounts.middleware import PrivateResponseMiddleware


class PrivateResponseTests(SimpleTestCase):
    def test_workspace_routes_are_private_even_when_mounted_under_a_prefix(self):
        request = RequestFactory().get("/team/chat/updates/")
        request.resolver_match = SimpleNamespace(app_name="workspace")
        response = PrivateResponseMiddleware(lambda request: HttpResponse("messages"))(request)
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")

    def test_session_pages_are_private_without_resolving_auth_or_querying_database(self):
        request = RequestFactory().get("/")
        request.resolver_match = SimpleNamespace(app_name="")
        request.session = SimpleNamespace(session_key="existing-session")
        response = PrivateResponseMiddleware(lambda request: HttpResponse("account navigation"))(request)
        self.assertIn("no-store", response["Cache-Control"])

    def test_anonymous_public_pages_keep_normal_cache_behavior(self):
        request = RequestFactory().get("/")
        request.resolver_match = SimpleNamespace(app_name="")
        response = PrivateResponseMiddleware(lambda request: HttpResponse("welcome"))(request)
        self.assertNotIn("Cache-Control", response)
