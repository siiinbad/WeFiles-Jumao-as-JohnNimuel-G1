from django import forms
from django.contrib.auth.forms import AuthenticationForm as DjangoAuthenticationForm, SetPasswordForm, UserCreationForm
from .models import User
from .avatars import AVATAR_CHOICES


class AuthenticationForm(DjangoAuthenticationForm):
    username = forms.CharField(label="Username or email", max_length=254)
    def get_invalid_login_error(self):
        # Give a recovery hint without revealing whether a username exists.
        return forms.ValidationError([
            *super().get_invalid_login_error().messages,
            "Your account must be approved and active to sign in. Contact a workspace Admin for account or password help.",
        ], code="invalid_login")


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(help_text="Your Admin uses this address to contact you about account access and password changes.")

    class Meta:
        model = User
        fields = ("username", "email", "display_name", "password1", "password2")

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=value).exists():
            raise forms.ValidationError("This username is already in use.")
        return value

    def clean_email(self):
        value = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise forms.ValidationError("This email address is already in use.")
        return value

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.MEMBER
        user.account_status = User.AccountStatus.PENDING
        user.is_active = False
        if commit:
            user.save()
        return user


class AccountAccessForm(forms.Form):
    role = forms.ChoiceField(choices=User.Role.choices)
    account_status = forms.ChoiceField(
        label="Account status", choices=User.AccountStatus.choices,
        help_text="Approved allows sign-in. Pending, Rejected and Inactive block access.",
    )
    version = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    confirm = forms.BooleanField(label="I confirm this account access change.")


class AdminPasswordForm(SetPasswordForm):
    admin_password = forms.CharField(
        label="Your current Admin password", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    version = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    confirm = forms.BooleanField(label="I confirm this password change and will notify the account holder.")

    def __init__(self, user, *args, actor, **kwargs):
        super().__init__(user, *args, **kwargs)
        self.actor = actor

    def clean_admin_password(self):
        value = self.cleaned_data['admin_password']
        if not self.actor.check_password(value):
            raise forms.ValidationError("Your current Admin password did not match.")
        return value


class AccountFilterForm(forms.Form):
    q = forms.CharField(label='Search members', max_length=100, required=False)
    status = forms.ChoiceField(required=False, choices=[('', 'All statuses'), *User.AccountStatus.choices])
    role = forms.ChoiceField(required=False, choices=[('', 'All roles'), *User.Role.choices])


class AvatarPicker(forms.RadioSelect):
    template_name = 'accounts/widgets/avatar_picker.html'

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context['widget']['invalid'] = context['widget']['attrs'].get('aria-invalid') == 'true'
        return context


class ProfileForm(forms.ModelForm):
    """Only these contact fields may change; never accept user IDs or roles."""
    class Meta:
        model = User
        fields = ("avatar_icon", "display_name", "username", "first_name", "last_name", "email")
        labels = {"avatar_icon": "Avatar", "first_name": "First name", "last_name": "Last name"}
        widgets = {
            "avatar_icon": AvatarPicker(),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['avatar_icon'].required = False
        self.fields['username'].required = False
        self.fields['email'].help_text = "Keep this address current so your Admin can contact you about password changes."

    def clean_username(self):
        value = self.cleaned_data.get('username', '').strip() or self.instance.username
        if User.objects.filter(username__iexact=value).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('This username is already in use.')
        return value

    def clean_avatar_icon(self):
        return self.cleaned_data.get('avatar_icon') or self.instance.avatar_icon

    def clean_display_name(self):
        return self.cleaned_data.get('display_name', '') if 'display_name' in self.data else self.instance.display_name

    def clean_email(self):
        value = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email address is already in use.")
        return value
