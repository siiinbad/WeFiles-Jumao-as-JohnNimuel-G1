from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST
from django.views.decorators.debug import sensitive_post_parameters
from .forms import AccountAccessForm, AccountFilterForm, AdminPasswordForm, AuthenticationForm, ProfileForm, RegistrationForm
from .models import User
from .permissions import role_required
from .services import change_account_access, change_account_password
from vault.selectors import DASHBOARD_RECENT_LIMIT, overview_for
from workspace.models import ActivityLog
from workspace.services import record_activity, storage_overview
from workspace.throttling import rate_limit


@require_http_methods(["GET", "HEAD"])
def home(request):
    return render(request, "home.html")


@require_http_methods(["GET", "POST"])
@rate_limit('register')
def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                account = form.save()
                record_activity(account, ActivityLog.Action.REGISTER, "user", account.pk)
                from workspace.notifications import notify_registration
                notify_registration(account)
        except IntegrityError:
            form.add_error(None, "That username or email was just registered. Choose another.")
        else:
            messages.success(request, "Your account has been created and is waiting for Admin approval.")
            return redirect("accounts:registered")
    return render(request, "accounts/register.html", {"form": form})


def registered(request):
    return render(request, "accounts/registered.html")


@require_http_methods(["GET", "POST"])
@rate_limit('login', limit=30)
def login(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = AuthenticationForm(request, data=request.POST if request.method == "POST" else None)
    next_url = request.POST.get("next", "") if request.method == "POST" else request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        next_url = ""
    if request.method == "POST" and form.is_valid():
        auth_login(request, form.get_user())
        messages.success(request, "You are now signed in.")
        return redirect(next_url or "accounts:dashboard")
    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
@login_required
def logout(request):
    if request.POST.get("confirm") != "yes":
        return render(request, "accounts/logout_confirm.html")
    auth_logout(request)
    messages.success(request, "You have been signed out.")
    return redirect("accounts:login")


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def dashboard(request):
    if request.user.role == User.Role.ADMIN:
        return redirect("accounts:admin_dashboard")
    if request.user.role == User.Role.MEMBER:
        return redirect("accounts:member_dashboard")
    raise PermissionDenied


@login_required
@role_required(User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def member_dashboard(request):
    return render(
        request,
        "accounts/member_dashboard.html",
        overview_for(request.user),
    )


@login_required
@role_required(User.Role.ADMIN)
@require_http_methods(["GET", "HEAD"])
def admin_dashboard(request):
    counts = User.objects.aggregate(
        total=Count("pk"),
        members=Count("pk", filter=Q(role=User.Role.MEMBER)),
        admins=Count("pk", filter=Q(role=User.Role.ADMIN)),
    )
    recent_users = User.objects.order_by("-date_joined", "-pk")[:DASHBOARD_RECENT_LIMIT]
    overview = overview_for(request.user)
    return render(
        request,
        "accounts/admin_dashboard.html",
        {
            "counts": counts,
            "recent_users": recent_users,
            "pending_count": User.objects.filter(account_status=User.AccountStatus.PENDING).count(),
            "recent_activities": ActivityLog.objects.order_by("-pk")[:DASHBOARD_RECENT_LIMIT],
            "storage": storage_overview(used=overview["storage_bytes"]),
            **overview,
        },
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def profile(request):
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                account = form.save(commit=False)
                account.save(update_fields=["first_name", "last_name", "email", "avatar_icon", "display_name", "username"])
                record_activity(request.user, ActivityLog.Action.PROFILE, "user", request.user.pk)
        except IntegrityError:
            form.add_error("email", "This email address was just registered. Choose another.")
        else:
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
@role_required(User.Role.ADMIN)
@require_http_methods(["GET", "HEAD"])
def account_list(request):
    form = AccountFilterForm(request.GET)
    accounts = User.objects.order_by("-date_joined", "-pk")
    if form.is_valid():
        if query := form.cleaned_data['q']:
            accounts = accounts.filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(display_name__icontains=query))
        if status := form.cleaned_data['status']:
            accounts = accounts.filter(account_status=status)
        if role := form.cleaned_data['role']:
            accounts = accounts.filter(role=role)
    else:
        accounts = accounts.none()
    page = Paginator(accounts, 25).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, "accounts/account_list.html", {"page_obj": page, 'filter_form': form, 'filters': params.urlencode()})


@login_required
@role_required(User.Role.ADMIN)
@require_http_methods(["GET", "POST"])
def account_access(request, pk):
    account = get_object_or_404(User, pk=pk)
    protected = account.is_staff or account.is_superuser
    form = AccountAccessForm(
        request.POST if request.method == "POST" else None,
        initial={"role": account.role, "account_status": account.account_status, "version": account.session_version},
    )
    if request.method == "POST" and form.is_valid():
        try:
            account = change_account_access(
                request.user, account.pk, role=form.cleaned_data["role"],
                account_status=form.cleaned_data["account_status"], version=form.cleaned_data["version"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Access updated for {account.username}: {account.get_role_display()}, {account.get_account_status_display()}.")
            if account.pk == request.user.pk:
                update_session_auth_hash(request, account)
                return redirect('accounts:dashboard')
            return redirect("accounts:account_list")
    return render(request, "accounts/account_access.html", {"account": account, "form": form, "protected": protected})


@sensitive_post_parameters('admin_password', 'new_password1', 'new_password2')
@login_required
@role_required(User.Role.ADMIN)
@require_http_methods(['GET', 'POST'])
@rate_limit('admin-password', limit=10)
def account_password(request, pk):
    account = get_object_or_404(User, pk=pk)
    if account.is_staff or account.is_superuser:
        raise PermissionDenied
    form = AdminPasswordForm(
        account, request.POST if request.method == 'POST' else None, actor=request.user,
        initial={'version': account.session_version},
    )
    if request.method == 'POST' and form.is_valid():
        try:
            account = change_account_password(
                request.user, account.pk, password=form.cleaned_data['new_password1'],
                admin_password=form.cleaned_data['admin_password'], version=form.cleaned_data['version'],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            if account.pk == request.user.pk:
                update_session_auth_hash(request, account)
            messages.success(request, f"Password changed for {account.username}. Notify the account holder at {account.email} using your email service.")
            return redirect('accounts:account_password', pk=account.pk)
    return render(request, 'accounts/account_password.html', {'account': account, 'form': form})


def forbidden(request, exception=None):
    return render(request, "errors/error.html", {"code": 403, "reason": "You do not have permission to open this page."}, status=403)


def bad_request(request, exception=None):
    return render(None, 'errors/error.html', {'code': 400, 'reason': 'We could not understand that request. Return to the page and try again.'}, status=400)


def csrf_failure(request, reason=''):
    return render(None, 'errors/error.html', {'code': 403, 'reason': 'Your secure form session could not be verified. Refresh the page and submit again.'}, status=403)


def not_found(request, exception=None):
    return render(request, "errors/error.html", {"code": 404, "reason": "This page could not be found."}, status=404)


def server_error(request):
    # Do not query a user's session while handling a possible database outage.
    return render(None, "errors/error.html", {"code": 500, "reason": "We could not complete that request. Please try again later."}, status=500)
