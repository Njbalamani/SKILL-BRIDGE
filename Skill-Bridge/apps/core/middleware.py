"""Middleware that logs mutating requests for security review."""

from .services.audit import log_action


class AuditLogMiddleware:
    SKIP_PREFIXES = ("/api/token", "/static/", "/media/", "/admin/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.user.is_authenticated:
            path = request.path
            if not any(path.startswith(prefix) for prefix in self.SKIP_PREFIXES):
                log_action(
                    request.user,
                    request.method,
                    path,
                    description=f"{request.method} {path} -> {response.status_code}",
                    request=request,
                )
        return response
