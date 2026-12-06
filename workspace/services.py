from django.conf import settings
from django.db.models import Sum
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.exceptions import PermissionDenied
from accounts.models import User
from .models import ActivityLog, ChatMessage, WorkspaceSettings


def record_activity(actor, action, entity_type, entity_id="", description=""):
    return ActivityLog.objects.create(
        actor=actor if actor is not None and actor.is_authenticated else None,
        actor_label=actor.username if actor is not None and actor.is_authenticated else "System operator",
        action=action, entity_type=entity_type, entity_id=str(entity_id), description=description[:500],
    )


def locked_actor(user, *, admin=False):
    current = User.objects.select_for_update().filter(pk=user.pk, is_active=True, account_status=User.AccountStatus.APPROVED).first()
    if (current is None or not current.email_confirmed or current.role not in User.Role.values or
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


def preferences():
    return WorkspaceSettings.objects.filter(pk=1).first() or WorkspaceSettings()


def upload_limit_bytes():
    return min(settings.MAX_UPLOAD_BYTES, preferences().max_upload_mib * 1024 * 1024)


def storage_overview(*, used=None):
    if used is None:
        from vault.models import VaultFile
        used = VaultFile.objects.aggregate(total=Sum("size_bytes", default=0))["total"]
    limit = preferences().storage_limit_mib
    capacity = limit * 1024 * 1024 if limit else None
    return {"used": used, "capacity": capacity, "remaining": max(0, capacity - used) if capacity else None}


@transaction.atomic
def change_settings(user, *, max_upload_mib, storage_limit_mib, version):
    config, _ = WorkspaceSettings.objects.get_or_create(pk=1)
    config = WorkspaceSettings.objects.select_for_update().get(pk=config.pk)
    actor = locked_actor(user, admin=True)
    if version != config.version:
        raise ValidationError("Settings changed while you were reviewing them. Reload and review again.")
    config.max_upload_mib, config.storage_limit_mib = max_upload_mib, storage_limit_mib
    config.full_clean()
    if storage_limit_mib and storage_limit_mib * 1024 * 1024 < storage_overview()["used"]:
        raise ValidationError("The storage limit cannot be lower than the space already used.")
    config.version += 1
    config.save()
    record_activity(actor, ActivityLog.Action.SETTINGS, "settings", config.pk, "Upload and storage limits updated.")
    return config
