from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.test import SimpleTestCase, override_settings

from accounts.templatetags.ui import versioned_static


class AssetVersionTests(SimpleTestCase):
    @override_settings(DEBUG=True)
    def test_local_url_changes_only_when_asset_contents_change(self):
        with TemporaryDirectory() as directory:
            css = Path(directory) / "theme.css"
            css.write_text("body { background: #121a12; }")
            with patch("accounts.templatetags.ui.finders.find", return_value=str(css)), patch("accounts.templatetags.ui.static", return_value="/static/theme.css"):
                before = versioned_static("theme.css")
                self.assertEqual(versioned_static("theme.css"), before)
                css.write_text("body { background: #111113; }")
                after = versioned_static("theme.css")
                self.assertNotEqual(after, before)
                self.assertEqual(urlsplit(after).path, "/static/theme.css")
                self.assertRegex(parse_qs(urlsplit(after).query)["v"][0], r"^[0-9a-f]{12}$")

    @override_settings(DEBUG=False)
    def test_production_keeps_manifest_versioning_without_reading_sources(self):
        with patch("accounts.templatetags.ui.static", return_value="/static/theme.123abc.css"), patch("accounts.templatetags.ui.finders.find") as finder:
            self.assertEqual(versioned_static("theme.css"), "/static/theme.123abc.css")
        finder.assert_not_called()

    @override_settings(DEBUG=True)
    def test_welcome_page_requests_versioned_theme_files(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for filename in ("tokens", "app", "vault"):
            self.assertRegex(html, rf'/static/css/{filename}\.css\?v=[0-9a-f]{{12}}')
        self.assertIn('name="theme-color" content="#18181b"', html)
