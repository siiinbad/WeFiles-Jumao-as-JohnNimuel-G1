from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

from .models import ActivityLog
from .services import record_activity


@receiver(user_logged_in)
def log_sign_in(sender, user, **kwargs):
    record_activity(user, ActivityLog.Action.LOGIN, "user", user.pk)


@receiver(user_logged_out)
def log_sign_out(sender, user, **kwargs):
    if user is not None and user.is_authenticated:
        record_activity(user, ActivityLog.Action.LOGOUT, "user", user.pk)
