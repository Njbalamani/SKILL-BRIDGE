"""Mentor dashboard operations and student-facing mentor guidance."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.decorators import mentor_required, student_required
from apps.core.services.audit import log_action
from apps.students.models import StudentProfile

from .forms import MentorFeedbackForm, MentorProfileForm, MentorTaskForm, SessionForm
from .models import MentorAssignment, MentorTask


@mentor_required
def mentor_profile(request):
    profile = request.user.mentor_profile
    form = MentorProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Mentor profile updated.")
        return redirect("mentors:profile")
    return render(request, "mentors/profile.html", {"form": form, "profile": profile})


@mentor_required
def students(request):
    mentor = request.user.mentor_profile
    assignments = mentor.assignments.filter(status="active").select_related("student", "student__user")
    return render(request, "mentors/students.html", {"assignments": assignments})


@mentor_required
def student_detail(request, pk):
    mentor = request.user.mentor_profile
    student = get_object_or_404(
        StudentProfile, pk=pk, mentor_assignments__mentor=mentor, mentor_assignments__status="active"
    )
    task_form = MentorTaskForm(request.POST or None)
    feedback_form = MentorFeedbackForm(request.POST or None)
    session_form = SessionForm(request.POST or None)
    if request.method == "POST":
        action = request.POST.get("action")
        forms = {"task": task_form, "feedback": feedback_form, "session": session_form}
        form = forms.get(action)
        if form and form.is_valid():
            obj = form.save(commit=False)
            if action == "task":
                obj.student = student
                obj.mentor = mentor
            elif action == "feedback":
                obj.student = student
                obj.mentor = mentor
            else:
                obj.student = student
                obj.mentor = mentor
            obj.save()
            log_action(request.user, "CREATE", action.title(), obj.pk, f"For student {student.id}", request)
            messages.success(request, f"{action.title()} saved.")
            return redirect("mentors:student_detail", pk=pk)
        messages.error(request, "Please correct the errors below.")
    from apps.core.services.analytics import student_stats

    return render(
        request,
        "mentors/student_detail.html",
        {
            "student": student,
            "stats": student_stats(student),
            "task_form": task_form,
            "feedback_form": feedback_form,
            "session_form": session_form,
            "tasks": student.mentor_tasks.select_related("mentor"),
            "feedback": student.mentor_feedback.select_related("mentor"),
            "sessions": student.mentoring_sessions.select_related("mentor"),
        },
    )


@student_required
def my_guidance(request):
    student = request.user.student_profile
    return render(
        request,
        "mentors/my_guidance.html",
        {
            "assignments": student.mentor_assignments.select_related("mentor", "mentor__user"),
            "tasks": student.mentor_tasks.select_related("mentor", "mentor__user"),
            "feedback": student.mentor_feedback.select_related("mentor", "mentor__user"),
            "sessions": student.mentoring_sessions.select_related("mentor", "mentor__user"),
        },
    )


@require_POST
@student_required
def update_task(request, pk):
    task = get_object_or_404(MentorTask, pk=pk, student=request.user.student_profile)
    task.status = (
        MentorTask.Status.COMPLETED if task.status != MentorTask.Status.COMPLETED else MentorTask.Status.ASSIGNED
    )
    task.student_remarks = request.POST.get("remarks", task.student_remarks)
    task.save()
    messages.success(request, "Task updated.")
    return redirect("mentors:my_guidance")


@require_POST
@mentor_required
def assign_student(request):
    mentor = request.user.mentor_profile
    student_id = request.POST.get("student_id")
    student = get_object_or_404(StudentProfile, pk=student_id)
    if mentor.assignments.filter(student=student).exists():
        messages.warning(request, "This student is already assigned to you.")
    elif mentor.assignments.filter(status="active").count() >= mentor.max_students:
        messages.error(request, "Your mentoring capacity is full.")
    else:
        MentorAssignment.objects.create(
            mentor=mentor, student=student, assigned_by=request.user, notes=request.POST.get("notes", "")
        )
        messages.success(request, "Student assigned to you.")
    return redirect("mentors:students")
