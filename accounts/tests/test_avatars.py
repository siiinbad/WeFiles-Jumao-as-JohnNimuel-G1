from django.test import TestCase
from accounts.forms import ProfileForm
from accounts.models import User
from accounts.avatars import AVATAR_KEYS


class AvatarTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('portrait', 'portrait@example.test', 'Portrait-pass!374', account_status='APPROVED')

    def test_profile_persists_allowlisted_portrait_and_display_name(self):
        self.client.force_login(self.user)
        response = self.client.post('/accounts/profile/', {'email': self.user.email, 'avatar_icon': 'portrait-30', 'display_name': 'My display name'})
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.avatar_icon, 'portrait-30')
        self.assertEqual(self.user.get_full_name(), 'My display name')
        self.assertContains(self.client.get('/accounts/profile/'), 'data-portrait="portrait-30"')

    def test_invalid_avatar_rejected_and_missing_value_preserved(self):
        self.assertIn(self.user.avatar_icon, AVATAR_KEYS)
        self.assertFalse(ProfileForm({'email': self.user.email, 'avatar_icon': 'https://attacker.test/track'}, instance=self.user).is_valid())
        form = ProfileForm({'email': self.user.email}, instance=self.user)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['avatar_icon'], self.user.avatar_icon)
