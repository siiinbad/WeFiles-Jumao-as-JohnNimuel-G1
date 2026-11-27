from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.exceptions import PermissionDenied
from accounts.models import User
from .models import ActivityLog, ChatMessage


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


@transaction.atomic
def send_message(user, body, submission_id):
    actor = locked_actor(user)
    body = body.strip()
    if not body or len(body) > 4000:
        raise ValidationError("Enter a message between 1 and 4,000 characters.")
    existing = ChatMessage.objects.filter(sender=actor, submission_id=submission_id).first()
    if existing:
        if existing.body != body:
            raise ValidationError("This form already sent another message. Reload before sending again.")
        return existing, False
    if ChatMessage.objects.filter(sender=actor, created_at__gte=timezone.now() - timedelta(minutes=1)).count() >= 30:
        raise ValidationError("Please wait a moment before sending more messages.")
    message = ChatMessage.objects.create(sender=actor, sender_label=actor.username, body=body, submission_id=submission_id)
    record_activity(actor, ActivityLog.Action.CHAT, "message", message.pk)
    return message, True
