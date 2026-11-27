from django import forms
from .models import ActivityLog


class ActivityFilterForm(forms.Form):
    q = forms.CharField(label="Search activity", required=False, max_length=100)
    action = forms.ChoiceField(required=False, choices=[("", "All actions"), *ActivityLog.Action.choices])

