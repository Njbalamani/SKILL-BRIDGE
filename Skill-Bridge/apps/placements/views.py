"""Placement officer operations: records, eligibility and reports."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.decorators import placement_required
from apps.core.services.analytics import placement_stats
from apps.core.services.audit import log_action
from apps.opportunities.models import JobApplication
from apps.students.models import StudentProfile

from .forms import EligibilityForm
from .models import PlacementEligibility
from .reports import export_csv, export_pdf


@placement_required
def student_records(request):
    students = StudentProfile.objects.select_related("user").order_by("user__full_name")
    departments = students.values_list("department", flat=True).distinct()
    department = request.GET.get("department", "")
    search = request.GET.get("q", "")
    if department:
        students = students.filter(department=department)
    if search:
        students = students.filter(user__full_name__icontains=search) | students.filter(user__email__icontains=search)
    return render(
        request,
        "placements/students.html",
        {
            "students": students,
            "departments": departments,
            "department": department,
            "search": search,
            "stats": placement_stats(request.user),
        },
    )


@placement_required
def eligibility(request, student_id):
    student = get_object_or_404(StudentProfile, pk=student_id)
    record, _ = PlacementEligibility.objects.get_or_create(student=student)
    form = EligibilityForm(request.POST or None, instance=record)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.reviewed_by = request.user
        obj.save()
        log_action(request.user, "UPDATE", "PlacementEligibility", obj.pk, f"Student {student_id}", request)
        messages.success(request, "Eligibility updated.")
        return redirect("placements:students")
    return render(request, "placements/eligibility.html", {"form": form, "student": student, "record": record})


@placement_required
def applications(request):
    applications = JobApplication.objects.select_related("student", "student__user", "content_type").order_by(
        "-updated_at"
    )
    status = request.GET.get("status", "")
    if status:
        applications = applications.filter(status=status)
    return render(
        request,
        "placements/applications.html",
        {
            "applications": applications,
            "status_choices": JobApplication.Status.choices,
            "current_status": status,
        },
    )


@require_POST
@placement_required
def application_status(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    status = request.POST.get("status")
    if status in dict(JobApplication.Status.choices):
        application.status = status
        application.notes = request.POST.get("notes", application.notes)
        application.save()
        log_action(request.user, "UPDATE", "JobApplication", pk, f"Status -> {status}", request)
        messages.success(request, "Application status updated.")
    return redirect("placements:applications")


@placement_required
def analytics_view(request):
    return render(request, "placements/analytics.html", {"stats": placement_stats(request.user)})


@placement_required
def report_view(request):
    return render(request, "placements/reports.html", {"stats": placement_stats(request.user)})


@placement_required
def export_report(request, fmt):
    log_action(request.user, "EXPORT", "PlacementReport", 0, f"Format: {fmt}", request)
    return export_csv() if fmt == "csv" else export_pdf()
