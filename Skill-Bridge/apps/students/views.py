"""Student profile, skills, AI analysis, roadmap, resume and analytics views."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.decorators import student_required
from apps.core.services.audit import log_action
from apps.core.services.resume import ResumeValidationError

from .forms import (
    CareerGoalForm,
    CertificationForm,
    LearningTaskForm,
    ProjectForm,
    ResumeUploadForm,
    RoadmapForm,
    SkillAssessmentForm,
    SkillGapForm,
    StudentProfileForm,
    StudentSkillForm,
)
from .models import (
    CareerGoal,
    CareerRoadmap,
    Certification,
    LearningTask,
    Project,
    ResumeAnalysis,
    RoadmapTask,
    SkillAssessmentResult,
    SkillGapAnalysis,
    StudentSkill,
)
from .services import course_suggestions_for_analysis, run_gap_analysis, run_resume_analysis, run_roadmap_generation


def _student(request):
    return request.user.student_profile


def _delete(models, request, model, pk, redirect_to):
    obj = get_object_or_404(model, pk=pk, student=_student(request))
    obj.delete()
    log_action(request.user, "DELETE", model.__name__, pk, request=request)
    messages.success(request, "Item deleted.")
    return redirect(redirect_to)


@student_required
def profile_view(request):
    student = _student(request)
    profile_form = StudentProfileForm(instance=student)
    skill_form = StudentSkillForm()
    project_form = ProjectForm()
    certification_form = CertificationForm()
    task_form = LearningTaskForm()
    goal_form = CareerGoalForm()
    assessment_form = SkillAssessmentForm()

    if request.method == "POST":
        action = request.POST.get("action")
        forms_map = {
            "profile": (profile_form := StudentProfileForm(request.POST, request.FILES, instance=student)),
            "skill": (skill_form := StudentSkillForm(request.POST)),
            "project": (project_form := ProjectForm(request.POST)),
            "certification": (certification_form := CertificationForm(request.POST)),
            "task": (task_form := LearningTaskForm(request.POST)),
            "goal": (goal_form := CareerGoalForm(request.POST)),
            "assessment": (assessment_form := SkillAssessmentForm(request.POST)),
        }
        form = forms_map.get(action)
        if form and form.is_valid():
            instance = form.save(commit=False)
            instance.student = student
            instance.save()
            log_action(
                request.user,
                "CREATE" if action != "profile" else "UPDATE",
                action.title(),
                instance.pk,
                request=request,
            )
            messages.success(request, f"{action.title()} saved successfully.")
            return redirect("students:profile")
        messages.error(request, "Please correct the highlighted errors.")

    context = {
        "student": student,
        "profile_form": profile_form,
        "skill_form": skill_form,
        "project_form": project_form,
        "certification_form": certification_form,
        "task_form": task_form,
        "goal_form": goal_form,
        "assessment_form": assessment_form,
        "skills": student.student_skills.select_related("skill"),
        "projects": student.projects.all(),
        "certifications": student.certifications.all(),
        "tasks": student.learning_tasks.all(),
        "goals": student.career_goals.all(),
        "assessment_history": student.skill_assessments.select_related("skill"),
    }
    return render(request, "students/profile.html", context)


@require_POST
@student_required
def delete_item(request, model_name, pk):
    mapping = {
        "skill": StudentSkill,
        "project": Project,
        "certification": Certification,
        "task": LearningTask,
        "assessment": SkillAssessmentResult,
    }
    model = mapping.get(model_name)
    if not model:
        messages.error(request, "Unknown item type.")
        return redirect("students:profile")
    return _delete(None, request, model, pk, "students:profile")


@student_required
def skill_analysis_view(request):
    student = _student(request)
    form = SkillGapForm(request.POST or None)
    analysis = None
    if request.method == "POST" and form.is_valid():
        analysis = run_gap_analysis(
            student,
            form.cleaned_data["target_role"],
            form.cleaned_data["domain"],
        )
        log_action(
            request.user, "AI_ANALYSIS", "SkillGapAnalysis", analysis.pk, f"Target: {analysis.target_role}", request
        )
        messages.success(request, f"Analysis complete using the {analysis.engine} engine.")
        return redirect("students:skill_analysis", analysis_id=analysis.id)
    analysis_id = request.GET.get("analysis_id") or request.resolver_match.kwargs.get("analysis_id")
    if analysis_id:
        analysis = get_object_or_404(SkillGapAnalysis, pk=analysis_id, student=student)
    else:
        analysis = student.skill_gap_analyses.order_by("-created_at").first()
    return render(
        request,
        "students/skill_analysis.html",
        {
            "form": form,
            "analysis": analysis,
            "history": student.skill_gap_analyses.all()[:10],
            "courses": course_suggestions_for_analysis(analysis) if analysis else [],
            "active_skills": student.student_skills.select_related("skill"),
        },
    )


@student_required
def roadmap_view(request):
    student = _student(request)
    form = RoadmapForm(student, request.POST or None)
    roadmap = None
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        roadmap = run_roadmap_generation(
            student,
            data["domain"] or data["target_role"],
            data["target_role"],
            data["experience_level"],
            data["hours_per_day"],
            data["duration_weeks"],
            data["goal"],
        )
        log_action(request.user, "AI_ANALYSIS", "CareerRoadmap", roadmap.pk, request=request)
        messages.success(request, f"Roadmap generated using the {roadmap.engine} engine.")
        return redirect("students:roadmap", roadmap_id=roadmap.id)
    roadmap_id = request.GET.get("roadmap_id") or request.resolver_match.kwargs.get("roadmap_id")
    if roadmap_id:
        roadmap = get_object_or_404(CareerRoadmap, pk=roadmap_id, student=student)
    else:
        roadmap = student.roadmaps.order_by("-created_at").first()
    tasks = roadmap.tasks.all() if roadmap else []
    grouped = {}
    for task in tasks:
        grouped.setdefault(task.week, []).append(task)
    return render(
        request,
        "students/roadmap.html",
        {
            "form": form,
            "roadmap": roadmap,
            "grouped_tasks": grouped,
            "progress": roadmap.progress_percent if roadmap else 0,
            "history": student.roadmaps.all(),
        },
    )


@require_POST
@student_required
def toggle_task(request, pk):
    task = get_object_or_404(RoadmapTask, pk=pk, roadmap__student=_student(request))
    task.is_completed = not task.is_completed
    task.save()
    messages.success(request, "Task progress updated.")
    return redirect("students:roadmap", roadmap_id=task.roadmap_id)


@student_required
def resume_view(request):
    student = _student(request)
    form = ResumeUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            analysis = run_resume_analysis(
                student,
                form.cleaned_data["resume"],
                form.cleaned_data["job_role"],
                form.cleaned_data["job_description"],
            )
            log_action(request.user, "UPLOAD", "ResumeAnalysis", analysis.pk, request=request)
            messages.success(request, "Resume analysed successfully.")
            return redirect("students:resume", analysis_id=analysis.id)
        except ResumeValidationError as exc:
            messages.error(request, str(exc))
    analysis_id = request.GET.get("analysis_id") or request.resolver_match.kwargs.get("analysis_id")
    analysis = None
    if analysis_id:
        analysis = get_object_or_404(ResumeAnalysis, pk=analysis_id, student=student)
    else:
        analysis = student.resume_analyses.order_by("-created_at").first()
    return render(
        request,
        "students/resume.html",
        {
            "form": form,
            "analysis": analysis,
            "history": student.resume_analyses.select_related("resume").all()[:10],
        },
    )


@student_required
def analytics_view(request):
    from apps.core.services.analytics import student_stats

    student = _student(request)
    stats = student_stats(student)
    skill_labels = [item.skill.name for item in student.student_skills.all()]
    skill_values = [item.score for item in student.student_skills.all()]
    attempt_data = [
        {"label": item.assessment.category, "value": float(item.percentage)}
        for item in student.attempts.filter(status="completed").order_by("submitted_at")
    ]
    application_data = [
        {"label": key.replace("_", " ").title(), "value": value}
        for key, value in stats["applications_by_status"].items()
    ]
    return render(
        request,
        "students/analytics.html",
        {
            "stats": stats,
            "skill_labels": skill_labels,
            "skill_values": skill_values,
            "attempt_data": attempt_data,
            "application_data": application_data,
        },
    )


@require_POST
@student_required
def goal_delete(request, pk):
    return _delete(None, request, CareerGoal, pk, "students:profile")


@student_required
def roadmap_delete(request, pk):
    roadmap = get_object_or_404(CareerRoadmap, pk=pk, student=_student(request))
    roadmap.delete()
    messages.success(request, "Roadmap deleted.")
    return redirect("students:roadmap")
