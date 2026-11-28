"""Global template context."""

from django.conf import settings

from .models import Notification


def platform_context(request):
    unread = 0
    if request.user.is_authenticated:
        unread = Notification.objects.filter(user=request.user, is_read=False).count()
    return {
        "platform_name": "SkillBridge",
        "platform_tagline": "AI-Powered Skill Development & Career Management",
        "unread_notifications": unread,
        "ai_enabled": settings.AI_ENABLED,
        "app_version": "1.0.0",
    }
