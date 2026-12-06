import logging
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import views
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator

from .models import User
from .permissions import role_required
from workspace.throttling import rate_limit

logger = logging.getLogger(__name__)


@method_decorator(rate_limit('password-reset'), name='dispatch')
class PasswordResetView(views.PasswordResetView):
    template_name = "accounts/auth_form.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")
    extra_context = {"title": "Reset password", "intro": "Enter your account email. If an active account matches, we will send a recovery link.", "submit_label": "Send recovery link"}

    def form_valid(self, form):
        origin = urlsplit(settings.SITE_URL)
        try:
            form.save(request=self.request, use_https=origin.scheme == "https",
                      domain_override=origin.netloc, email_template_name=self.email_template_name,
                      subject_template_name=self.subject_template_name,
                      from_email=settings.DEFAULT_FROM_EMAIL)
        except Exception:
            # Preserve the same response for unknown emails and delivery outages.
            logger.warning("Password recovery email delivery failed")
        from django.shortcuts import redirect
        return redirect(self.success_url)


class PasswordResetDoneView(views.PasswordResetDoneView):
    template_name = "accounts/auth_done.html"
    extra_context = {"title": "Check your email", "intro": "If an active account matches that email, a recovery link has been sent. Check your spam folder or contact the workspace operator if it does not arrive."}


class PasswordResetConfirmView(views.PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class PasswordResetCompleteView(views.PasswordResetCompleteView):
    template_name = "accounts/auth_done.html"
    extra_context = {"title": "Password reset", "intro": "Your password was changed. Sign in with your new password."}


@method_decorator([login_required, role_required(User.Role.ADMIN, User.Role.MEMBER)], name="dispatch")
@method_decorator(rate_limit('password-change', limit=10), name='dispatch')
class PasswordChangeView(views.PasswordChangeView):
    template_name = "accounts/auth_form.html"
    success_url = reverse_lazy("accounts:password_change_done")
    extra_context = {"title": "Change password", "submit_label": "Change password"}


class PasswordChangeDoneView(views.PasswordChangeDoneView):
    template_name = "accounts/auth_done.html"
    extra_context = {"title": "Password changed", "intro": "Your new password is saved. You remain signed in on this device."}
