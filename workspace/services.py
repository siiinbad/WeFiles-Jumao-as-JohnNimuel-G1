from django.core.exceptions import PermissionDenied
from accounts.models import User
from .models import ActivityLog


def record_activity(actor, action, entity_type, entity_id="", description=""):
    return ActivityLog.objects.create(
        actor=actor if actor is not None and actor.is_authenticated else None,
        actor_label=actor.username if actor is not None and actor.is_authenticated else "System operator",
        action=action, entity_type=entity_type, entity_id=str(entity_id), description=description[:500],
    )



def locked_actor(user, *, admin=False):
    current = User.objects.select_for_update().filter(pk=user.pk, is_active=True, account_status=User.AccountStatus.APPROVED).first()
    if (current is None or current.role not in User.Role.values or
            current.session_version != user.session_version or (admin and current.role != User.Role.ADMIN)):
        raise PermissionDenied
    return current

