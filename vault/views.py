import logging
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q
from django.db.models.functions import Lower
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from accounts.models import User
from accounts.permissions import role_required
from workspace.models import ActivityLog
from workspace.services import record_activity

from .forms import FileFilterForm, FileForm, FolderForm, UploadForm
from .models import Folder, VaultFile
from .previews import image_mime, preview_kind, text_preview
from .selectors import file_type_filter, managed_files, managed_folders, upload_folders, visible_files, visible_folders
from .services import delete_file, delete_folder, save_folder, update_file, upload_file

logger = logging.getLogger(__name__)


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def preview(request, pk):
    file = get_object_or_404(visible_files(request.user), pk=resolve_uuid(pk))
    kind = preview_kind(file)
    context = {"file": file, "kind": kind}
    try:
        if kind == "image":
            image_mime(file)
        elif kind == "text":
            context["text"], context["truncated"] = text_preview(file)
            record_activity(request.user, ActivityLog.Action.PREVIEW, "file", file.pk, file.name)
    except ValidationError as error:
        context.update(kind="unsupported", preview_error=" ".join(error.messages))
    except OSError:
        raise Http404("This file is unavailable. Please contact an administrator.") from None
    return render(request, "vault/preview.html", context)


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def preview_content(request, pk):
    file = get_object_or_404(visible_files(request.user), pk=resolve_uuid(pk))
    try:
        mime = image_mime(file)
        response = FileResponse(file.blob.open("rb"), filename=file.original_name, content_type=mime)
    except (OSError, ValidationError):
        raise Http404("This image preview is unavailable.") from None
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox; frame-ancestors 'self'"
    record_activity(request.user, ActivityLog.Action.PREVIEW, "file", file.pk, file.name)
    return response


def resolve_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise Http404("That item could not be found.") from None


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def file_list(request, folder_id=None, saved_only=False):
    folder = None
    if folder_id:
        folder = get_object_or_404(visible_folders(request.user), pk=resolve_uuid(folder_id))
    params = request.GET.copy()
    if saved_only:
        params['saved'] = 'on'
    filters = FileFilterForm(params, user=request.user)
    valid_filters = filters.is_valid()
    values = filters.cleaned_data if valid_filters else {}
    query = values.get("q", "")
    files = visible_files(request.user)
    if values.get('saved') == 'on':
        files = files.filter(is_saved=True)
    folders = visible_folders(request.user)
    if saved_only:
        folders = folders.none()
    if folder:
        files = files.filter(folder=folder)
    if folder or not query:
        folders = folders.filter(parent=folder)
    if query:
        files = files.filter(Q(name__icontains=query) | Q(original_name__icontains=query) | Q(description__icontains=query))
        folders = folders.filter(name__icontains=query)
    if kind := values.get("file_type"):
        files = files.filter(file_type_filter(kind))
    if owner := values.get("owner"):
        files = files.filter(owner=owner)
        folders = folders.filter(owner=owner)
    access = values.get("access")
    if access == "mine":
        files, folders = files.filter(owner=request.user), folders.filter(owner=request.user)
    elif access in ("private", "shared"):
        files, folders = files.filter(folder__visibility=access), folders.filter(visibility=access)
    orderings = {"newest": ("-created_at", "-pk"), "oldest": ("created_at", "pk"), "name": (Lower("name"), "pk"), "size": ("-size_bytes", "-pk")}
    files = files.order_by(*orderings[values.get("sort") or "newest"])
    if not valid_filters:
        files, folders = files.none(), folders.none()
    page = Paginator(files, 25).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    breadcrumbs = []
    ancestor = folder
    while ancestor:
        breadcrumbs.insert(0, ancestor)
        ancestor = ancestor.parent
    return render(request, "vault/list.html", {
        "files": page.object_list, "folders": folders, "folder": folder,
        "page_obj": page, "file_count": page.paginator.count, "filter_form": filters, "filters": params.urlencode(),
        "query": query, "breadcrumbs": breadcrumbs,
        "saved_only": saved_only,
        "can_manage_folder": folder is not None and (request.user.role == User.Role.ADMIN or folder.owner_id == request.user.pk),
        "can_upload": folder is None or folder.owner_id == request.user.pk or folder.visibility == Folder.Visibility.SHARED,
    })


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def upload(request):
    initial = {}
    if request.GET.get("folder"):
        initial["folder"] = get_object_or_404(
            upload_folders(request.user), pk=resolve_uuid(request.GET["folder"])
        )
    form = UploadForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        user=request.user,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        try:
            file = upload_file(
                request.user,
                form.cleaned_data["file"],
                form.cleaned_data["folder"],
                form.cleaned_data["description"],
            )
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
        except IntegrityError:
            form.add_error(None, "The destination changed. Please try again.")
        except OSError:
            logger.warning("Private file upload failed")
            form.add_error(None, "The file could not be stored. Please try again shortly.")
        else:
            messages.success(request, "Your file has been uploaded.")
            return redirect("vault:detail", pk=file.pk)
    return render(
        request,
        "vault/form.html",
        {"form": form, "title": "Upload a file", "submit_label": "Upload file", "upload": True},
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def folder_create(request):
    initial = {}
    if request.GET.get("parent"):
        initial["parent"] = get_object_or_404(
            Folder.objects.filter(owner=request.user),
            pk=resolve_uuid(request.GET["parent"]),
        )
    form = FolderForm(request.POST if request.method == "POST" else None, user=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        folder = form.save(commit=False)
        try:
            save_folder(request.user, folder)
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
        except IntegrityError:
            form.add_error("name", "A folder with this name already exists here.")
        else:
            messages.success(request, "Folder created.")
            return redirect("vault:folder", folder_id=folder.pk)
    return render(
        request,
        "vault/form.html",
        {"form": form, "title": "Create a folder", "submit_label": "Create folder"},
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def folder_edit(request, pk):
    folder = get_object_or_404(managed_folders(request.user), pk=resolve_uuid(pk))
    form = FolderForm(request.POST if request.method == "POST" else None, instance=folder, user=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            save_folder(request.user, form.save(commit=False))
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
        except IntegrityError:
            form.add_error("name", "A folder with this name already exists here.")
        else:
            messages.success(request, "Folder updated.")
            return redirect("vault:folder", folder_id=folder.pk)
    return render(
        request,
        "vault/form.html",
        {"form": form, "title": "Edit folder", "submit_label": "Save changes"},
    )


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def file_detail(request, pk):
    file = get_object_or_404(visible_files(request.user), pk=resolve_uuid(pk))
    return render(request, "vault/detail.html", {"file": file, "can_manage_file": request.user.role == User.Role.ADMIN or file.owner_id == request.user.pk})


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def file_edit(request, pk):
    file = get_object_or_404(managed_files(request.user), pk=resolve_uuid(pk))
    form = FileForm(request.POST if request.method == "POST" else None, instance=file, user=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            update_file(request.user, form.save(commit=False))
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
        except IntegrityError:
            form.add_error(None, "The destination changed. Please try again.")
        else:
            messages.success(request, "File details updated.")
            return redirect("vault:detail", pk=file.pk)
    return render(
        request,
        "vault/form.html",
        {"form": form, "title": "Edit file details", "submit_label": "Save changes"},
    )


def _delete_item(request, pk, item_type):
    queryset = managed_files(request.user) if item_type == "file" else managed_folders(request.user)
    item = get_object_or_404(queryset, pk=resolve_uuid(pk))
    if request.method == "POST":
        if request.POST.get("confirm") != "yes":
            messages.error(request, "Please confirm the deletion.")
        else:
            try:
                (delete_file if item_type == "file" else delete_folder)(request.user, item)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            else:
                messages.success(request, f"{item_type.title()} deleted.")
                return redirect("vault:list")
    return render(request, "vault/confirm_delete.html", {"object": item, "item_type": item_type})


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def file_delete(request, pk):
    return _delete_item(request, pk, "file")


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
def folder_delete(request, pk):
    return _delete_item(request, pk, "folder")


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "HEAD"])
def download(request, pk):
    file = get_object_or_404(visible_files(request.user), pk=resolve_uuid(pk))
    try:
        response = FileResponse(
            file.blob.open("rb"),
            as_attachment=True,
            filename=file.name,
            content_type="application/octet-stream",
        )
    except (FileNotFoundError, OSError):
        logger.warning("A private download object was unavailable")
        raise Http404("This file is unavailable. Please contact an administrator.") from None
    response["X-Content-Type-Options"] = "nosniff"
    record_activity(request.user, ActivityLog.Action.DOWNLOAD, "file", file.pk, file.name)
    return response


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_POST
def favorite(request, pk):
    from django.db import transaction
    from workspace.services import locked_actor
    from .models import Favorite
    with transaction.atomic():
        actor = locked_actor(request.user)
        file = get_object_or_404(visible_files(actor), pk=resolve_uuid(pk))
        desired = request.POST.get('is_saved')
        if desired not in {'0', '1'}:
            messages.error(request, 'Choose whether to save or remove this file.')
        elif desired == '1':
            Favorite.objects.get_or_create(user=actor, file=file)
            messages.success(request, 'File saved.')
        else:
            Favorite.objects.filter(user=actor, file=file).delete()
            messages.success(request, 'File removed from saved.')
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect('vault:detail', pk=pk)
