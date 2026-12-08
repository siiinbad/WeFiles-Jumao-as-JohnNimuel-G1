import logging

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.http import require_http_methods

from .models import User
from .tokens import verification_token
from workspace.throttling import rate_limit

logger = logging.getLogger(__name__)


def send_verification(user):
    path = reverse('accounts:verify', kwargs={'uidb64': urlsafe_base64_encode(force_bytes(user.pk)), 'token': verification_token.make_token(user)})
    try:
        sent = send_mail('Verify your WeFiles email',
                  f'Confirm your email using this link:\n{settings.SITE_URL}{path}\nAn Admin must also approve new registrations before sign-in.',
                  settings.DEFAULT_FROM_EMAIL, [user.pending_email or user.email], fail_silently=False)
    except Exception as exc:
        # Error types help operators diagnose SMTP failures without logging
        # credentials, recipients, confirmation URLs or provider responses.
        logger.warning('Verification email delivery failed (%s). Check the email provider settings.', type(exc).__name__)
        return False
    if sent != 1:
        logger.warning('Verification email backend did not accept the message. Check the email provider settings.')
        return False
    return True


def verification_delivery_hint():
    if settings.DEBUG and settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
        return 'In this local setup, open the verification link printed in the Django terminal.'
    return 'Check your inbox and spam folder for the verification link.'


def token_user(uidb64):
    try:
        pk = int(urlsafe_base64_decode(uidb64).decode())
        return User.objects.filter(pk=pk).first() if 0 < pk <= 9223372036854775807 else None
    except (ValueError, TypeError, UnicodeError, OverflowError):
        return None


@require_http_methods(['GET', 'POST'])
@rate_limit('verification', limit=10)
def verify(request, uidb64, token):
    user = token_user(uidb64)
    valid = bool(user and verification_token.check_token(user, token))
    if request.method == 'POST' and valid:
        try:
            with transaction.atomic():
                user = User.objects.select_for_update().filter(pk=user.pk).first()
                if user is None or not verification_token.check_token(user, token):
                    raise ValidationError('This verification link has already been used.')
                if user.pending_email:
                    if User.objects.filter(email__iexact=user.pending_email).exclude(pk=user.pk).exists():
                        raise ValidationError('That email is now in use. Choose another email in account settings.')
                    user.email, user.pending_email = user.pending_email, ''
                user.email_verified_at = timezone.now()
                user.email_verification_required = True
                user.save(update_fields=['email', 'pending_email', 'email_verified_at', 'email_verification_required'])
        except (IntegrityError, ValidationError):
            messages.error(request, 'This email could not be confirmed. Request a new link or choose another email.')
        else:
            messages.success(request, 'Email verified. New registrations also need Admin approval before sign-in.')
            return redirect('accounts:profile' if request.user.is_authenticated else 'accounts:login')
    return render(request, 'accounts/verify.html', {'valid': valid}, status=200 if valid or request.method == 'GET' else 400)


class ResendForm(forms.Form):
    email = forms.EmailField(label='Account email')


@require_http_methods(['GET', 'POST'])
@rate_limit('resend')
def resend(request):
    form = ResendForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.filter(Q(email__iexact=form.cleaned_data['email']) | Q(pending_email__iexact=form.cleaned_data['email'])).first()
        if user and (not user.email_confirmed or user.pending_email):
            send_verification(user)
        # Keep the same response for unknown accounts, already-verified users
        # and delivery outages, without falsely promising a successful send.
        messages.info(request, 'Verification request received. If an account needs verification, follow its confirmation link. '
                      + verification_delivery_hint() + ' If no link arrives, contact the workspace operator.')
        return redirect('accounts:resend')
    return render(request, 'accounts/auth_form.html', {'form': form, 'title': 'Resend verification', 'submit_label': 'Send verification link'})
