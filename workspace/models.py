import uuid

from django.conf import settings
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
