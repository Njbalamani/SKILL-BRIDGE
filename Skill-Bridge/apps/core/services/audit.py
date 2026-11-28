"""Audit logging helpers."""

from django.db.models import Q

from apps.core.models import AuditLog


def log_action(
    user, action: str, resource: str = "", object_id=None, description: str = "", request=None, metadata=None
) -> AuditLog:
    action = "" if action is None else str(action)
    resource = "" if resource is None else str(resource)
    description = "" if description is None else str(description)
    ip = None
    agent = ""
    if request is not None:
        meta = getattr(request, "META", {}) or {}
        forwarded = meta.get("HTTP_X_FORWARDED_FOR", "")
        ip = (forwarded.split(",")[0].strip() or meta.get("REMOTE_ADDR")) or None
        agent = meta.get("HTTP_USER_AGENT", "")[:500]
    return AuditLog.objects.create(
        user=user if user and getattr(user, "is_authenticated", False) else None,
        action=action[:40],
        resource=resource[:120],
        object_id=str(object_id) if object_id is not None else "",
        description=description[:2000],
        ip_address=ip,
        user_agent=agent,
        metadata=metadata or {},
    )


def search_audit_logs(term: str = "", action: str = ""):
    qs = AuditLog.objects.select_related("user").all()
    if term:
        qs = qs.filter(Q(description__icontains=term) | Q(resource__icontains=term) | Q(user__email__icontains=term))
    if action:
        qs = qs.filter(action=action)
    return qs
