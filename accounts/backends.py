from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

from .models import User


class ApprovedAccountBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        identity = (username or "").strip()
        try:
            user = User.objects.get(Q(username__iexact=identity) | Q(email__iexact=identity))
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            User().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user

    def user_can_authenticate(self, user):
        # ModelBackend also calls this when loading an existing session.
        return (super().user_can_authenticate(user) and
                user.account_status == User.AccountStatus.APPROVED and
                user.role in User.Role.values and user.email_confirmed)
