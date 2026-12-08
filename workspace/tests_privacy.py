from django.test import SimpleTestCase, override_settings


class PrivacyTests(SimpleTestCase):
    @override_settings(PRIVACY_CONTACT='Workspace operator', SECURITY_RETENTION_DAYS=20, ACTIVITY_RETENTION_DAYS=60)
    def test_public_privacy_page_reflects_configured_contact_and_retention(self):
        response = self.client.get('/privacy/')
        self.assertContains(response, 'Workspace operator')
        self.assertContains(response, '20 days')
        self.assertContains(response, '60 days')
        self.assertContains(response, 'Contact your workspace Admin for password changes')
        self.assertNotContains(response, 'confirm a new email')
