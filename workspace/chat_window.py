"""The desktop window uses the existing conversation and message service."""
import uuid

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from accounts.models import User
from accounts.permissions import role_required
from .forms import ChatForm
from .models import ChatMessage
from .services import send_message


def message_data(message):
    return {
        "id": str(message.pk), "sender_label": message.sender_label,
        "body": message.body, "created_at": message.created_at,
    }


@login_required
@role_required(User.Role.ADMIN, User.Role.MEMBER)
@require_http_methods(["GET", "POST"])
@ensure_csrf_cookie
def chat_window(request):
    if request.method == "GET":
        recent = list(ChatMessage.objects.order_by("-pk")[:50])
        recent.reverse()
        return JsonResponse({
            "messages": [message_data(message) for message in recent],
            "submission_id": str(uuid.uuid4()),
        })
    form = ChatForm(request.POST)
    if form.is_valid():
        try:
            message, created = send_message(request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            return JsonResponse({
                "message": message_data(message), "created": created,
                "submission_id": str(uuid.uuid4()),
            }, status=201 if created else 200)
    return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
