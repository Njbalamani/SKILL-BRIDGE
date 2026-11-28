"""Administrator portal: users, roles, catalogues, activity and settings."""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.decorators import admin_required
from apps.core.models import AuditLog, Course, PlatformSetting, Skill
from apps.core.services.analytics import admin_stats
from apps.core.services.audit import log_action, search_audit_logs
from apps.students.models import MentorProfile, StudentProfile

from .forms import AdminUserCreateForm, CourseForm, PlatformSettingForm, SkillForm, UserRoleForm


@admin_required
def users(request):
    User = get_user_model()
    queryset = User.objects.all().order_by("-created_at")
    role = request.GET.get("role", "")
    search = request.GET.get("q", "")
    if role:
        queryset = queryset.filter(role=role)
    if search:
        queryset = queryset.filter(full_name__icontains=search) | queryset.filter(email__icontains=search)
    create_form = AdminUserCreateForm(request.POST or None)
    if request.method == "POST" and create_form.is_valid():
        user = create_form.save()
        log_action(request.user, "CREATE", "User", user.pk, f"Created {user.role} account", request)
        messages.success(request, f"Created account for {user.email}.")
        return redirect("admin_portal:users")
    return render(
        request,
        "admin_portal/users.html",
        {
            "users": queryset,
            "create_form": create_form,
            "role": role,
            "search": search,
            "roles": Role.choices,
            "stats": admin_stats(),
        },
    )


@require_POST
@admin_required
def update_user(request, pk):
    user = get_object_or_404(get_user_model(), pk=pk)
    form = UserRoleForm(request.POST, instance=user)
    if form.is_valid():
        form.save()
        log_action(request.user, "UPDATE", "User", pk, f"Role: {user.role}, active: {user.is_active}", request)
        messages.success(request, "User access updated.")
    return redirect("admin_portal:users")


@admin_required
def catalogues(request):
    course_form = CourseForm(request.POST or None)
    skill_form = SkillForm(request.POST or None)
    if request.method == "POST":
        if "course_submit" in request.POST and course_form.is_valid():
            course_form.save()
            messages.success(request, "Course added.")
        elif "skill_submit" in request.POST and skill_form.is_valid():
            skill_form.save()
            messages.success(request, "Skill added.")
        return redirect("admin_portal:catalogues")
    return render(
        request,
        "admin_portal/catalogues.html",
        {
            "course_form": course_form,
            "skill_form": skill_form,
            "courses": Course.objects.prefetch_related("skills"),
            "skills": Skill.objects.all(),
        },
    )


@require_POST
@admin_required
def delete_catalogue(request, model, pk):
    mapping = {"course": Course, "skill": Skill}
    obj = get_object_or_404(mapping[model], pk=pk)
    obj.delete()
    log_action(request.user, "DELETE", model.title(), pk, request=request)
    messages.success(request, "Catalogue item deleted.")
    return redirect("admin_portal:catalogues")


@admin_required
def mentors(request):
    return render(
        request,
        "admin_portal/mentors.html",
        {
            "mentors": MentorProfile.objects.select_related("user").all(),
            "students": StudentProfile.objects.select_related("user"),
        },
    )


@admin_required
def activity(request):
    logs = search_audit_logs(request.GET.get("q", ""), request.GET.get("action", ""))
    return render(
        request,
        "admin_portal/activity.html",
        {
            "logs": logs[:200],
            "actions": AuditLog.objects.values_list("action", flat=True).distinct(),
            "stats": admin_stats(),
        },
    )


@admin_required
def platform_settings(request):
    form = PlatformSettingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        key = form.cleaned_data["key"]
        PlatformSetting.objects.update_or_create(
            key=key,
            defaults={"value": form.cleaned_data["value"], "description": form.cleaned_data["description"]},
        )
        log_action(request.user, "UPDATE", "PlatformSetting", key, request=request)
        messages.success(request, "Setting saved.")
        return redirect("admin_portal:settings")
    return render(
        request,
        "admin_portal/settings.html",
        {
            "form": form,
            "settings": PlatformSetting.objects.all(),
            "stats": admin_stats(),
        },
    )
