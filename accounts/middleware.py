from django.conf import settings
from django.utils.cache import patch_cache_control


class SafeErrorPagesMiddleware:
    """Keep development diagnostics out of HTTP error responses as well."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if settings.DEBUG and response.status_code in {404, 500}:
            from .views import not_found, server_error

            # Rendering without a request avoids session/database access while
            # handling an outage. Exceptions remain available in server logs.
            safe = not_found(None) if response.status_code == 404 else server_error(None)
            for name, value in response.items():
                if name.lower() not in {"content-type", "content-length"}:
                    safe[name] = value
            safe.cookies.update(response.cookies)
            patch_cache_control(safe, private=True, no_store=True)
            return safe
        return response


class PrivateResponseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        match = getattr(request, "resolver_match", None)
        private_app = match is not None and match.app_name in {"accounts", "vault", "workspace", "admin"}
        session = getattr(request, "session", None)
        # Checking the session key does not query the database, including while
        # rendering a database-outage error page.
        has_session = session is not None and bool(session.session_key)
        if private_app or has_session or request.path.startswith(("/accounts/", "/maintenance/", "/vault/")):
            patch_cache_control(response, private=True, no_store=True)
            response["X-Robots-Tag"] = "noindex, nofollow"
        return response
