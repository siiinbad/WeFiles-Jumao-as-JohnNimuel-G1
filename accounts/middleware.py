from django.utils.cache import patch_cache_control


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
