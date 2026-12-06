from django.test import SimpleTestCase, Client, RequestFactory
from accounts.views import bad_request


class FriendlyErrorTests(SimpleTestCase):
    def test_bad_request_hides_exception_details_without_database_queries(self):
        response = bad_request(RequestFactory().get('/'), ValueError('PRIVATE_DETAIL'))
        self.assertEqual(response.status_code, 400)
        self.assertNotContains(response, 'PRIVATE_DETAIL', status_code=400)

    def test_csrf_failure_is_branded_and_hides_internal_diagnostics(self):
        response = Client(enforce_csrf_checks=True).post('/accounts/login/', {})
        self.assertContains(response, 'Your secure form session could not be verified.', status_code=403)
        self.assertNotContains(response, 'CSRF cookie not set', status_code=403)
