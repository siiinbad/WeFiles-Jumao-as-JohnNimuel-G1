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
        self.user.display_name = 'Existing display name'
        self.assertIn(self.user.avatar_icon, AVATAR_KEYS)
        self.assertFalse(ProfileForm({'email': self.user.email, 'avatar_icon': 'https://attacker.test/track'}, instance=self.user).is_valid())
        form = ProfileForm({'email': self.user.email}, instance=self.user)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['avatar_icon'], self.user.avatar_icon)
        self.assertEqual(form.cleaned_data['display_name'], 'Existing display name')

    def test_invalid_avatar_opens_the_picker_and_preserves_the_saved_choice(self):
        self.client.force_login(self.user)
        original = self.user.avatar_icon
        response = self.client.post('/accounts/profile/', {'email': self.user.email, 'avatar_icon': 'not-an-avatar'})
        self.assertTrue(response.context['form']['avatar_icon'].errors)
        self.assertContains(response, '<details class="avatar-picker-disclosure" open>')
        self.user.refresh_from_db()
        self.assertEqual(self.user.avatar_icon, original)

    def test_username_edit_is_unique_and_does_not_change_privileges(self):
        User.objects.create_user('taken', 'taken@example.test', 'Portrait-pass!374')
        self.client.force_login(self.user)
        data = {'email': self.user.email, 'username': 'TAKEN', 'role': 'admin'}
        self.assertEqual(self.client.post('/accounts/profile/', data).status_code, 200)
        data['username'] = 'new-name'
        self.assertEqual(self.client.post('/accounts/profile/', data).status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'new-name')
        self.assertEqual(self.user.role, 'member')
