import csv
from django.contrib.auth.decorators import login_required
from django.http import StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe
from accounts.models import User
from accounts.permissions import role_required
from .selectors import filtered_files


def csv_safe(value):
    value = str(value or '')
    if value.lstrip().startswith(('=', '+', '-', '@')) or value.startswith(('\t', '\r', '\n')):
        return "'" + value
    return value


class Echo:
    def write(self, value):
        return value


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_safe
def export_csv(request):
    files, form = filtered_files(request.user, request.GET)
    if not form.is_valid():
        return render(request, 'vault/export_error.html', {'form': form}, status=400)
    writer = csv.writer(Echo())

    def rows():
        yield writer.writerow(['Name', 'Description', 'Folder', 'Access', 'Size (bytes)', 'Uploaded by', 'Uploaded at'])
        for file in files.iterator(chunk_size=500):
            yield writer.writerow([csv_safe(value) for value in [file.name, file.description, file.folder.name, file.folder.visibility, file.size_bytes, file.owner.username, file.created_at.isoformat()]])
    response = StreamingHttpResponse(rows(), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="wefiles-inventory.csv"'
    return response
