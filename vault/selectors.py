"""Role-scoped reads shared by the vault and dashboard presentation."""
from django.db.models import Count, Exists, OuterRef, Q, Sum
from accounts.models import User
from .models import Favorite, Folder, VaultFile

FILE_TYPES = {
    "image": (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".tif", ".tiff", ".avif"),
    "text": (".txt", ".csv", ".md", ".log", ".json", ".xml", ".yaml", ".yml", ".py", ".js", ".css", ".html"),
    "document": (".pdf", ".doc", ".docx", ".odt", ".ppt", ".pptx", ".xls", ".xlsx", ".ods", ".rtf"),
    "archive": (".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"),
}


def file_type_filter(kind):
    condition = Q(pk__in=[])
    extensions = FILE_TYPES.get(kind, ()) if kind != "other" else sum(FILE_TYPES.values(), ())
    for extension in extensions:
        condition |= Q(original_name__iendswith=extension)
    return ~condition if kind == "other" else condition


def visible_files(user):
    files = VaultFile.objects.select_related("owner", "folder").annotate(is_saved=Exists(Favorite.objects.filter(user=user, file=OuterRef('pk'))))
    return files if user.role == User.Role.ADMIN else files.filter(Q(owner=user) | Q(folder__visibility=Folder.Visibility.SHARED))


def visible_folders(user):
    folders = Folder.objects.select_related("owner", "parent")
    return folders if user.role == User.Role.ADMIN else folders.filter(Q(owner_id=user.pk) | Q(visibility=Folder.Visibility.SHARED))


def managed_files(user):
    files = visible_files(user)
    return files if user.role == User.Role.ADMIN else files.filter(owner=user)


def managed_folders(user):
    folders = visible_folders(user)
    return folders if user.role == User.Role.ADMIN else folders.filter(owner=user)


def upload_folders(user):
    return Folder.objects.select_related("owner", "parent").filter(Q(owner_id=user.pk) | Q(visibility=Folder.Visibility.SHARED))


def overview_for(user):
    files = visible_files(user)
    stats = files.aggregate(total=Count("pk"), storage=Sum("size_bytes", default=0))
    return {
        "vault_file_count": stats["total"],
        "storage_bytes": stats["storage"],
        "folder_count": visible_folders(user).count(),
        "recent_files": files[:5],
    }
