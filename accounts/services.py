from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from .models import User
from workspace.models import ActivityLog
from workspace.services import record_activity


@transaction.atomic
def change_account_access(actor, account_id, *, role, account_status, version):
    # Lock actor and target in immutable PK order, matching file mutations.
    # A concurrent role/status change cannot change that lock order.
    accounts = {account.pk: account for account in User.objects.select_for_update().filter(
        Q(pk__in=[actor.pk, account_id]) | Q(role='admin', account_status='APPROVED', is_active=True),
    ).order_by("pk")}
    current_actor = accounts.get(actor.pk)
    if (current_actor is None or not actor.is_authenticated or
            not current_actor.is_active or not current_actor.email_confirmed or current_actor.account_status != User.AccountStatus.APPROVED or
            current_actor.role != User.Role.ADMIN or
            current_actor.session_version != actor.session_version):
        raise PermissionDenied
    account = get_object_or_404(User.objects.select_for_update(), pk=account_id)
    if account.pk == current_actor.pk and account_status != account.account_status:
        raise ValidationError("You cannot change your own approval status. Ask another workspace Admin.")
    if account.role == 'admin' and (role != 'admin' or account_status != 'APPROVED'):
        if not any(item.pk != account.pk and item.role == 'admin' and item.is_active and item.email_confirmed for item in accounts.values()):
            raise ValidationError('At least one approved Admin must remain.')
    if account.is_staff or account.is_superuser:
        raise ValidationError("This is a maintenance account. Its access is managed by the system operator.")
    if role not in User.Role.values or account_status not in User.AccountStatus.values:
        raise ValidationError("Choose a valid role and account status.")
    if account.session_version != version:
        raise ValidationError("This account changed while you were reviewing it. Reload the page and review again.")
    if (account.role, account.account_status) == (role, account_status):
        raise ValidationError("No access changes were selected.")
    account.role = role
    account.account_status = account_status
    account.is_active = account_status == User.AccountStatus.APPROVED
    account.session_version += 1
    account.save(update_fields=["role", "account_status", "is_active", "session_version"])
    record_activity(current_actor, ActivityLog.Action.ACCOUNT, "user", account.pk,
                    f"{account.username}: {account.get_role_display()}, {account.get_account_status_display()}.")
    from workspace.notifications import notify
    from django.urls import reverse
    notify(account, 'membership', f'Your access is now {account.get_role_display()}, {account.get_account_status_display()}.', reverse('accounts:status'))
    return account
