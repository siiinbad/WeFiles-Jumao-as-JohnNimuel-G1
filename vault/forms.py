from django import forms
from django.conf import settings
from django.db.models import Q

from .models import Folder, VaultFile, validate_name
from .selectors import upload_folders
from accounts.models import User
from workspace.services import upload_limit_bytes


class FolderForm(forms.ModelForm):
    visibility = forms.ChoiceField(
        choices=Folder.Visibility.choices, required=False,
        help_text="Shared folders let approved members read and upload files. Only empty folders can change sharing.",
    )
    class Meta:
        model = Folder
        fields = ["name", "parent", "visibility"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance._state.adding:
            self.instance.owner = user
        owner_id = self.instance.owner_id
        parent_folders = Folder.objects.filter(owner_id=owner_id)
        self.fields["parent"].queryset = parent_folders
        self.fields["parent"].empty_label = "Vault root"
        if self.instance._state.adding and isinstance(self.initial.get("parent"), Folder):
            self.initial["visibility"] = self.initial["parent"].visibility
        if self.instance.pk:
            self.fields["parent"].queryset = self.fields["parent"].queryset.exclude(
                pk=self.instance.pk
            )

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        validate_name(name)
        return name

    def clean_visibility(self):
        return self.cleaned_data["visibility"] or self.instance.visibility


class FolderChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.name} — {obj.get_visibility_display()} ({obj.owner.username})"


class UploadForm(forms.Form):
    file = forms.FileField()
    folder = FolderChoiceField(
        queryset=Folder.objects.none(), empty_label="Choose a folder"
    )
    description = forms.CharField(
        max_length=1000, required=False, widget=forms.Textarea(attrs={"rows": 3})
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["folder"].queryset = upload_folders(user)
        self.fields["file"].help_text = (
            f"One file at a time, up to {upload_limit_bytes() // 1024 // 1024} MiB."
        )
        self.fields['file'].widget.attrs['data-max-bytes'] = upload_limit_bytes()
        self.order_fields(["folder", "file", "description"])

    def clean_file(self):
        upload = self.cleaned_data["file"]
        validate_name(upload.name)
        if len(upload.name) > 255:
            raise forms.ValidationError("Use a filename of 255 characters or fewer.")
        if upload.size == 0:
            raise forms.ValidationError("That file is empty. Choose a file with some content.")
        if upload.size > upload_limit_bytes():
            limit = upload_limit_bytes() // 1024 // 1024
            raise forms.ValidationError(f"Choose a file smaller than {limit} MiB.")
        return upload


class FileForm(forms.ModelForm):
    folder = FolderChoiceField(queryset=Folder.objects.none(), empty_label="Choose a folder")
    class Meta:
        model = VaultFile
        fields = ["name", "description", "folder"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        owner_id = self.instance.owner_id or user.pk
        self.fields["folder"].queryset = Folder.objects.select_related("owner").filter(Q(owner_id=owner_id) | Q(visibility=Folder.Visibility.SHARED))
        self.fields["folder"].empty_label = "Choose a folder"

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        validate_name(name)
        return name


class FileFilterForm(forms.Form):
    folder = forms.ModelChoiceField(label='Folder', required=False, queryset=Folder.objects.none(), empty_label='All folders')
    saved = forms.ChoiceField(label='Saved files', required=False, choices=[('', 'All files'), ('on', 'Saved only')])
    q = forms.CharField(label="Search files", required=False, max_length=100)
    file_type = forms.ChoiceField(label="File type", required=False, choices=[("", "All file types"), ("image", "Images"), ("text", "Text"), ("document", "Documents"), ("archive", "Archives"), ("other", "Other files")])
    owner = forms.ModelChoiceField(label="Uploaded by", required=False, queryset=User.objects.none(), empty_label="All uploaders")
    access = forms.ChoiceField(label="Access", required=False, choices=[("", "All accessible files"), ("mine", "My uploads"), ("private", "Private"), ("shared", "Shared")])
    sort = forms.ChoiceField(label="Sort files", required=False, choices=[("newest", "Newest first"), ("oldest", "Oldest first"), ("name", "Name A–Z"), ("size", "Largest first")])

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        from .selectors import visible_files
        from .selectors import visible_folders
        self.fields['folder'].queryset = visible_folders(user)
        self.fields["owner"].queryset = User.objects.filter(pk__in=visible_files(user).order_by().values("owner_id")).order_by("username")
        for name in ("file_type", "owner", "access", "sort", "saved", "folder"):
            self.fields[name].widget.attrs["class"] = "form-select"
