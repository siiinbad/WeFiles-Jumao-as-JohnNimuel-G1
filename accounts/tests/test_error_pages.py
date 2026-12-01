from django.http import Http404, HttpResponse
from django.test import Client, RequestFactory, SimpleTestCase, override_settings
from django.urls import include, path

from accounts.middleware import SafeErrorPagesMiddleware


def missing_view(request):
    raise Http404("PRIVATE_FILE_PATH")


def failing_view(request):
    raise RuntimeError("PRIVATE_DATABASE_CREDENTIAL")


urlpatterns = [
    path("missing/", missing_view),
    path("failure/", failing_view),
    path("", include("config.urls")),
]


@override_settings(DEBUG=True, ROOT_URLCONF=__name__)
class SafeErrorPagesTests(SimpleTestCase):
    def test_debug_404_hides_routes_and_exception_details(self):
        for url in ("/missing/", "/not-a-real-workspace-page/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "This page could not be found.", status_code=404)
                self.assertNotContains(response, "Using the URLconf", status_code=404)
                self.assertNotContains(response, "PRIVATE_FILE_PATH", status_code=404)
                self.assertIn("no-store", response["Cache-Control"])

    def test_debug_500_hides_tracebacks_without_database_access(self):
        client = Client(raise_request_exception=False)
        with self.assertLogs("django.request", level="ERROR"):
            response = client.get("/failure/")
        self.assertContains(response, "We could not complete that request.", status_code=500)
        self.assertNotContains(response, "PRIVATE_DATABASE_CREDENTIAL", status_code=500)
        self.assertNotContains(response, "Traceback", status_code=500)

    def test_replacing_error_body_preserves_security_headers_and_cookies(self):
        response = HttpResponse("PRIVATE_FILE_PATH", status=404)
        response["X-Frame-Options"] = "DENY"
        response["Content-Length"] = "17"
        response.delete_cookie("sessionid")
        with override_settings(ROOT_URLCONF="config.urls"):
            safe = SafeErrorPagesMiddleware(lambda request: response)(RequestFactory().get("/missing/"))
        self.assertEqual(safe["X-Frame-Options"], "DENY")
        self.assertNotIn("Content-Length", safe)
        self.assertEqual(safe.cookies["sessionid"]["max-age"], 0)
