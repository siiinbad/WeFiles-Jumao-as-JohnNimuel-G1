from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe
from accounts.models import User
from accounts.permissions import role_required
from .models import Notification


def notify(user, kind, text, destination=''):
    if destination and (not destination.startswith('/') or destination.startswith('//') or '\\' in destination):
        raise ValueError('Notifications require an internal destination.')
    return Notification.objects.create(recipient=user, kind=kind, text=text[:255], destination=destination)


def notify_registration(account):
    for admin in User.objects.filter(role='admin', account_status='APPROVED', is_active=True):
        if admin.email_confirmed:
            notify(admin, 'registration', 'A new member is waiting for approval.', reverse('accounts:account_access', args=[account.pk]))


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_safe
def notification_list(request):
    page = Paginator(Notification.objects.filter(recipient=request.user), 25).get_page(request.GET.get('page'))
    return render(request, 'workspace/notifications.html', {'page_obj': page})


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_safe
def unread(request):
    return JsonResponse({'unread': Notification.objects.filter(recipient=request.user, read_at__isnull=True).count()})


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_POST
def mark_read(request, pk):
    item = get_object_or_404(Notification, recipient=request.user, pk=pk)
    if item.read_at is None:
        item.read_at = timezone.now()
        item.save(update_fields=['read_at'])
    messages.success(request, 'Notification marked as read.')
    return redirect('workspace:notifications')


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_POST
def read_all(request):
    Notification.objects.filter(recipient=request.user, read_at__isnull=True).update(read_at=timezone.now())
    messages.success(request, "You're all caught up.")
    return redirect('workspace:notifications')
