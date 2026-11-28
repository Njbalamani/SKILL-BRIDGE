"""Job/internship portal and application tracking views."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.decorators import placement_required, student_required
from apps.core.services.audit import log_action

from .forms import ApplicationStatusForm, InternshipForm, JobForm
from .models import Internship, Job, JobApplication, SavedOpportunity

MODEL_MAP = {"job": Job, "internship": Internship}


def _resolve(kind, pk, active_only=True):
    model = MODEL_MAP.get(kind)
    if not model:
        return None, None
    filters = {"pk": pk}
    if active_only:
        filters["is_active"] = True
    return model, get_object_or_404(model, **filters)


@login_required
def portal(request):
    kind = request.GET.get("kind", "all")
    query = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    skill = request.GET.get("skill", "").strip()
    mode = request.GET.get("mode", "")

    jobs = Job.objects.filter(is_active=True).select_related("posted_by").prefetch_related("skills")
    internships = Internship.objects.filter(is_active=True).select_related("posted_by").prefetch_related("skills")
    if query:
        condition = Q(title__icontains=query) | Q(company__icontains=query)
        jobs = jobs.filter(condition)
        internships = internships.filter(condition)
    if location:
        jobs = jobs.filter(location__icontains=location)
        internships = internships.filter(location__icontains=location)
    if skill:
        jobs = jobs.filter(skills__name__icontains=skill)
        internships = internships.filter(skills__name__icontains=skill)
    if mode:
        jobs = jobs.filter(work_mode=mode)
        internships = internships.filter(work_mode=mode)

    student = getattr(request.user, "student_profile", None)
    saved_ids, applied_map = set(), {}
    if student:
        saved_ids = set(SavedOpportunity.objects.filter(student=student).values_list("object_id", flat=True))
        for application in JobApplication.objects.filter(student=student).select_related("content_type"):
            applied_map[(application.content_type.model, application.object_id)] = application

    entries = []
    if kind in {"all", "job"}:
        entries += [
            {
                "kind": "job",
                "object": item,
                "saved": item.id in saved_ids,
                "application": applied_map.get(("job", item.id)),
            }
            for item in jobs
        ]
    if kind in {"all", "internship"}:
        entries += [
            {
                "kind": "internship",
                "object": item,
                "saved": item.id in saved_ids,
                "application": applied_map.get(("internship", item.id)),
            }
            for item in internships
        ]
    entries.sort(key=lambda item: item["object"].created_at, reverse=True)

    return render(
        request,
        "opportunities/portal.html",
        {
            "entries": entries,
            "filters": {"kind": kind, "q": query, "location": location, "skill": skill, "mode": mode},
            "can_manage": request.user.role in {Role.PLACEMENT, Role.ADMIN},
        },
    )


@login_required
def detail(request, kind, pk):
    allow_inactive = request.user.role in {Role.PLACEMENT, Role.ADMIN}
    model, opportunity = _resolve(kind, pk, active_only=not allow_inactive)
    if not model:
        messages.error(request, "Unknown opportunity type.")
        return redirect("opportunities:portal")
    student = getattr(request.user, "student_profile", None)
    application = None
    saved = False
    if student:
        ctype = ContentType.objects.get_for_model(model)
        application = JobApplication.objects.filter(student=student, content_type=ctype, object_id=pk).first()
        saved = SavedOpportunity.objects.filter(student=student, content_type=ctype, object_id=pk).exists()
    return render(
        request,
        "opportunities/detail.html",
        {
            "kind": kind,
            "opportunity": opportunity,
            "application": application,
            "saved": saved,
            "status_choices": JobApplication.Status.choices,
            "student": student,
            "can_manage": request.user.role in {Role.PLACEMENT, Role.ADMIN},
        },
    )


@require_POST
@student_required
def save_opportunity(request, kind, pk):
    model, opportunity = _resolve(kind, pk)
    student = getattr(request.user, "student_profile", None)
    if not student or not model:
        messages.error(request, "Only students can save opportunities.")
        return redirect("opportunities:portal")
    ctype = ContentType.objects.get_for_model(model)
    saved = SavedOpportunity.objects.filter(student=student, content_type=ctype, object_id=pk).first()
    if saved:
        saved.delete()
        messages.info(request, "Removed from saved opportunities.")
    else:
        SavedOpportunity.objects.create(student=student, content_type=ctype, object_id=pk)
        messages.success(request, "Opportunity saved.")
    return redirect("opportunities:detail", kind=kind, pk=pk)


@require_POST
@student_required
def apply(request, kind, pk):
    model, opportunity = _resolve(kind, pk)
    student = getattr(request.user, "student_profile", None)
    if not student or not model:
        messages.error(request, "Only students can track applications.")
        return redirect("opportunities:detail", kind=kind, pk=pk)
    ctype = ContentType.objects.get_for_model(model)
    resume_id = request.POST.get("resume_id") or None
    resume = student.resumes.filter(pk=resume_id).first() if resume_id else None
    application, created = JobApplication.objects.update_or_create(
        student=student,
        content_type=ctype,
        object_id=pk,
        defaults={"status": JobApplication.Status.APPLIED, "application_date": timezone.localdate(), "resume": resume},
    )
    log_action(request.user, "APPLICATION", model.__name__, pk, "Marked as applied (internal tracking only)", request)
    messages.success(request, "Application marked as Applied in your tracker. No external submission was made.")
    return redirect("opportunities:detail", kind=kind, pk=pk)


@require_POST
@student_required
def update_status(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    student = getattr(request.user, "student_profile", None)
    if not student or application.student != student:
        messages.error(request, "You cannot update this application.")
        return redirect("opportunities:portal")
    form = ApplicationStatusForm(request.POST)
    if form.is_valid():
        application.status = form.cleaned_data["status"]
        application.notes = form.cleaned_data["notes"]
        application.save()
        messages.success(request, "Application status updated.")
    return redirect("opportunities:detail", kind=application.content_type.model, pk=application.object_id)


@placement_required
def manage(request, kind=None, pk=None):
    instance = None
    if pk:
        model = MODEL_MAP.get(kind)
        if not model:
            return redirect("opportunities:manage")
        instance = get_object_or_404(model, pk=pk)
        form_class = JobForm if isinstance(instance, Job) else InternshipForm
    else:
        form_class = InternshipForm if kind == "internship" else JobForm
    form = form_class(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.posted_by = request.user
        obj.save()
        form.save_m2m()
        log_action(request.user, "UPDATE" if instance else "CREATE", type(obj).__name__, obj.pk, request=request)
        messages.success(request, "Opportunity saved.")
        return redirect("opportunities:manage")
    return render(
        request,
        "opportunities/manage.html",
        {
            "form": form,
            "jobs": Job.objects.all().order_by("-created_at"),
            "internships": Internship.objects.all().order_by("-created_at"),
            "kind": kind or "job",
            "instance": instance,
        },
    )


@require_POST
@placement_required
def delete_opportunity(request, kind, pk):
    model, opportunity = _resolve(kind, pk, active_only=False)
    if model:
        opportunity.delete()
        log_action(request.user, "DELETE", model.__name__, pk, request=request)
        messages.success(request, "Opportunity deleted.")
    return redirect("opportunities:manage")
