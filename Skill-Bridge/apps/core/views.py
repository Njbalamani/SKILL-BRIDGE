"""Landing page, role router, notifications and settings views."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.forms import PasswordChangeForm, ProfileUpdateForm
from apps.accounts.models import Role
from apps.core.models import AuditLog, Notification, PlatformSetting
from apps.core.services.audit import log_action

from .services.analytics import admin_stats, mentor_stats, placement_stats, student_stats


def landing_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    from django.contrib.auth import get_user_model

    from apps.core.models import Course, Skill
    from apps.opportunities.models import Internship, Job

    return render(
        request,
        "landing.html",
        {
            "community_stats": {
                "learners": get_user_model().objects.filter(role="student").count(),
                "skills": Skill.objects.count(),
                "courses": Course.objects.filter(is_active=True).count(),
                "opportunities": Job.objects.filter(is_active=True).count()
                + Internship.objects.filter(is_active=True).count(),
            },
        },
    )


@login_required
def dashboard_home(request):
    role = request.user.role
    context = {}
    if role == Role.STUDENT:
        profile = getattr(request.user, "student_profile", None)
        if not profile:
            messages.warning(request, "Complete your student profile to continue.")
            return redirect("students:profile")
        context.update({"stats": student_stats(profile), "dashboard_type": "student", "profile": profile})
    elif role == Role.MENTOR:
        profile = getattr(request.user, "mentor_profile", None)
        context.update(
            {"stats": mentor_stats(profile) if profile else {}, "dashboard_type": "mentor", "profile": profile}
        )
    elif role == Role.PLACEMENT:
        context.update({"stats": placement_stats(request.user), "dashboard_type": "placement"})
    else:
        context.update({"stats": admin_stats(), "dashboard_type": "admin"})
    return render(request, "dashboard/home.html", context)


@login_required
def notification_list(request):
    notifications = Notification.objects.filter(user=request.user).order_by("-created_at")
    if request.method == "POST":
        notification_id = request.POST.get("notification_id")
        if notification_id == "all":
            notifications.filter(is_read=False).update(is_read=True)
        elif notification_id:
            notifications.filter(id=notification_id, user=request.user).update(is_read=True)
        messages.success(request, "Notification updated.")
        return redirect("core:notifications")
    return render(request, "core/notifications.html", {"notifications": notifications})


@require_POST
@login_required
def notification_read(request, pk):
    Notification.objects.filter(pk=pk, user=request.user).update(is_read=True)
    return redirect("core:notifications")


@login_required
def settings_page(request):
    profile_form = ProfileUpdateForm(instance=request.user)
    password_form = PasswordChangeForm(request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "profile":
            profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                log_action(request.user, "UPDATE", "User profile", request.user.id, request=request)
                messages.success(request, "Profile updated.")
                return redirect("core:settings")
        elif action == "password":
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                request.user.set_password(password_form.cleaned_data["new_password1"])
                request.user.save()
                log_action(request.user, "PASSWORD_CHANGE", "User", request.user.id, request=request)
                messages.success(request, "Password changed. Please sign in again.")
                return redirect("accounts:login")
    settings = PlatformSetting.objects.all()
    recent_logs = AuditLog.objects.filter(user=request.user).order_by("-created_at")[:10]
    return render(
        request,
        "core/settings.html",
        {
            "profile_form": profile_form,
            "password_form": password_form,
            "settings": settings,
            "recent_logs": recent_logs,
        },
    )


def health_check(request):
    return JsonResponse({"status": "ok", "service": "skillbridge"})


def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)


def error_500(request):
    return render(request, "errors/500.html", status=500)
