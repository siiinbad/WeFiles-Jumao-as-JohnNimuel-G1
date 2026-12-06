import uuid
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from .services import change_settings, preferences, send_message, storage_overview
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from accounts.models import User
from accounts.permissions import role_required
from .forms import ActivityFilterForm, ChatForm, CursorForm, SettingsForm
from .models import ActivityLog, ChatMessage
from django.conf import settings


@require_http_methods(['GET', 'HEAD'])
def privacy(request):
    return render(request, 'workspace/privacy.html', {'privacy_contact': settings.PRIVACY_CONTACT, 'security_days': settings.SECURITY_RETENTION_DAYS, 'activity_days': settings.ACTIVITY_RETENTION_DAYS})


@login_required
@role_required(User.Role.ADMIN)
@require_http_methods(["GET", "HEAD"])
def activity(request):
    form = ActivityFilterForm(request.GET)
    records = ActivityLog.objects.all()
    if form.is_valid():
        if action := form.cleaned_data["action"]:
            records = records.filter(action=action)
        if query := form.cleaned_data["q"]:
            records = records.filter(Q(actor_label__icontains=query) | Q(description__icontains=query) | Q(entity_id__icontains=query))
    else:
        records = records.none()
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "workspace/activity.html", {"form": form, "page_obj": Paginator(records, 50).get_page(request.GET.get("page")), "filters": params.urlencode()})


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def chat(request):
    cursor = CursorForm(request.GET)
    history = ChatMessage.objects.all()
    before = None
    if cursor.is_valid():
        before = cursor.cleaned_data.get("before")
        if before:
            history = history.filter(pk__lt=before)
    else:
        messages.error(request, "That message page is invalid. Showing the latest conversation.")
    form = ChatForm(request.POST if request.method == "POST" else None, initial={"submission_id": uuid.uuid4()})
    if request.method == "POST" and form.is_valid():
        try:
            message, created = send_message(request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Message sent." if created else "This message was already sent.")
            return redirect(f"{reverse('workspace:chat')}#message-{message.pk}")
    recent = list(history.order_by("-pk")[:50])
    recent.reverse()
    older = recent[0].pk if recent and ChatMessage.objects.filter(pk__lt=recent[0].pk).exists() else None
    return render(request, "workspace/chat.html", {
        "form": form, "chat_messages": recent, "older": older, "historical": bool(before),
        "cursor": recent[-1].pk if recent else 0,
    })


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def chat_updates(request):
    form = CursorForm(request.GET)
    if not form.is_valid():
        return JsonResponse({"error": "Invalid message cursor."}, status=400)
    records = list(ChatMessage.objects.filter(pk__gt=form.cleaned_data.get("after") or 0).order_by("pk").values("pk", "sender_label", "body", "created_at")[:100])
    for record in records:
        record["id"] = str(record.pop("pk"))
    return JsonResponse({"messages": records})


@login_required
@role_required(User.Role.ADMIN)
@require_http_methods(["GET", "POST"])
def configuration(request):
    config = preferences()
    form = SettingsForm(request.POST if request.method == "POST" else None, instance=config, initial={"version": config.version})
    if request.method == "POST" and form.is_valid():
        try:
            change_settings(request.user, max_upload_mib=form.cleaned_data["max_upload_mib"], storage_limit_mib=form.cleaned_data["storage_limit_mib"], version=form.cleaned_data["version"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Workspace limits updated.")
            return redirect("workspace:configuration")
    return render(request, "workspace/settings.html", {"form": form, "storage": storage_overview()})
