from django import forms
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.models import AnonymousUser
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .models import User
from .permissions import role_required


class DeleteAccountForm(forms.Form):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))
    confirm = forms.BooleanField(label='Permanently delete my account and personal uploads.')

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        value = self.cleaned_data['password']
        if not self.user.check_password(value):
            raise forms.ValidationError('Your current password did not match.')
        return value


@transaction.atomic
def erase_account(user):
    from vault.models import Folder, VaultFile
    from workspace.models import ActivityLog, ChatMessage
    users = list(User.objects.select_for_update().filter(
        Q(pk=user.pk) | Q(role='admin', account_status='APPROVED', is_active=True)).order_by('pk'))
    actor = next((item for item in users if item.pk == user.pk), None)
    if actor is None or not actor.is_active or not actor.email_confirmed or actor.session_version != user.session_version:
        raise PermissionDenied
    admins = [item for item in users if item.role == 'admin' and item.is_active and item.email_confirmed and item.pk != actor.pk]
    if actor.role == 'admin' and not admins:
        raise ValidationError('Appoint another approved Admin before deleting your account.')
    if actor.is_staff or actor.is_superuser:
        raise ValidationError('Maintenance accounts must be removed by the system operator.')
    # Chat senders are protected by the SDD. Check before changing any files,
    # folders or activity. Sending a message takes the same account row lock.
    if ChatMessage.objects.filter(sender=actor).exists():
        raise ValidationError(
            'Accounts with group chat history cannot be deleted. '
            'Ask a workspace Admin to deactivate your account; your messages and sender attribution will be preserved.'
        )
    shared = Folder.objects.filter(owner=actor, visibility=Folder.Visibility.SHARED)
    if VaultFile.objects.filter(folder__in=shared).exclude(owner=actor).exists() and not admins:
        raise ValidationError('An approved Admin must take responsibility for shared folders before account deletion.')
    # Preserve other members' uploads and the shared folder tree.
    if admins:
        for folder in shared.order_by('pk'):
            folder.owner = admins[0]
            folder.name = f'{folder.name[:60]} ({folder.pk.hex[:12]})'
            folder.save(update_fields=['owner', 'name'])
    ActivityLog.objects.filter(actor=actor).update(actor=None, actor_label='Deleted account', description='')
    ActivityLog.objects.filter(entity_type='user', entity_id=str(actor.pk)).update(entity_id='', description='')
    Folder.objects.filter(owner=actor).update(parent=None)
    actor.delete()  # File deletion signals queue byte cleanup after commit.


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(['GET', 'POST'])
def delete_account(request):
    from workspace.models import ChatMessage

    form = DeleteAccountForm(request.POST if request.method == 'POST' else None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        try:
            erase_account(request.user)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            # The logout signal must not reintroduce a reference to the erased row.
            request.user = AnonymousUser()
            logout(request)
            messages.success(request, 'Your account and personal uploads were deleted. Private storage cleanup will retry automatically if needed.')
            return redirect('accounts:login')
    return render(request, 'accounts/delete.html', {
        'form': form,
        'has_chat_history': ChatMessage.objects.filter(sender=request.user).exists(),
    })
