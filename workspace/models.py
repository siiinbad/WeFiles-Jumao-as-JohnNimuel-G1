import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual


class ActivityLog(models.Model):
    class Action(models.TextChoices):
        REGISTER = "register", "Account registered"
        LOGIN = "login", "Signed in"
        LOGOUT = "logout", "Signed out"
        PROFILE = "profile", "Profile updated"
        ACCOUNT = "account", "Account access changed"
        UPLOAD = "upload", "File uploaded"
        DOWNLOAD = "download", "File downloaded"
        PREVIEW = "preview", "File previewed"
        FILE_UPDATE = "file_update", "File updated"
        FILE_DELETE = "file_delete", "File deleted"
        FOLDER_CREATE = "folder_create", "Folder created"
        FOLDER_UPDATE = "folder_update", "Folder updated"
        FOLDER_DELETE = "folder_delete", "Folder deleted"
        CHAT = "chat", "Message sent"
        SETTINGS = "settings", "Settings changed"

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    actor_label = models.CharField(max_length=150)
    action = models.CharField(max_length=24, choices=Action.choices)
    entity_type = models.CharField(max_length=30)
    entity_id = models.CharField(max_length=64, blank=True)
    description = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [models.CheckConstraint(
            condition=models.Q(action__in=["register", "login", "logout", "profile", "account", "upload", "download", "preview", "file_update", "file_delete", "folder_create", "folder_update", "folder_delete", "chat", "settings"]),
            name="workspace_activity_action_valid",
        )]


class ChatMessage(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="chat_messages")
    sender_label = models.CharField(max_length=150, editable=False)
    body = models.TextField(max_length=4000)
    submission_id = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["sender", "created_at"])]
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(fields=["sender", "submission_id"], name="workspace_chat_submission_unique"),
            models.CheckConstraint(condition=models.Q(body__regex=r"\S") & LessThanOrEqual(Length("body"), 4000), name="workspace_chat_body_nonempty"),
        ]


class WorkspaceSettings(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    max_upload_mib = models.PositiveIntegerField(default=50, validators=[MinValueValidator(1), MaxValueValidator(50)])
    storage_limit_mib = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    version = models.PositiveIntegerField(default=0, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(pk=1), name="workspace_settings_singleton"),
            models.CheckConstraint(condition=models.Q(max_upload_mib__gte=1, max_upload_mib__lte=50), name="workspace_upload_limit_valid"),
            models.CheckConstraint(condition=models.Q(storage_limit_mib__isnull=True) | models.Q(storage_limit_mib__gte=1), name="workspace_storage_limit_valid"),
        ]


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    kind = models.CharField(max_length=30)
    text = models.CharField(max_length=255)
    destination = models.CharField(max_length=255, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [models.Index(fields=['recipient', 'read_at', 'created_at'])]


class RateLimitBucket(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    started_at = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)
