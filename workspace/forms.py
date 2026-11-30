from django import forms
from .models import ActivityLog, WorkspaceSettings


class ActivityFilterForm(forms.Form):
    q = forms.CharField(label="Search activity", required=False, max_length=100)
    action = forms.ChoiceField(required=False, choices=[("", "All actions"), *ActivityLog.Action.choices])


class ChatForm(forms.Form):
    body = forms.CharField(label="Message", max_length=4000, widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Write to your group…"}))
    submission_id = forms.UUIDField(widget=forms.HiddenInput)


class CursorForm(forms.Form):
    after = forms.IntegerField(required=False, min_value=0, max_value=9223372036854775807)
    before = forms.IntegerField(required=False, min_value=1, max_value=9223372036854775807)


class SettingsForm(forms.ModelForm):
    version = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    confirm = forms.BooleanField(label="I confirm these workspace limits.")

    class Meta:
        model = WorkspaceSettings
        fields = ["max_upload_mib", "storage_limit_mib"]
        labels = {"max_upload_mib": "Maximum upload size (MiB)", "storage_limit_mib": "Workspace storage limit (MiB)"}
        help_texts = {
            "max_upload_mib": "Choose 1–50 MiB. The server upload ceiling still applies.",
            "storage_limit_mib": "Leave blank for no additional app quota. Your storage provider's limit still applies.",
        }
