from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from accounts.models import User
from accounts.permissions import role_required
from .forms import ActivityFilterForm
from .models import ActivityLog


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

