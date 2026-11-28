"""Assessment taking, automatic evaluation and question-bank management."""

from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.decorators import admin_required, student_required
from apps.core.services.audit import log_action

from .forms import AssessmentForm, QuestionForm
from .models import Assessment, AssessmentAnswer, AssessmentAttempt, Question


@student_required
def assessment_center(request):
    student = request.user.student_profile
    assessments = Assessment.objects.filter(is_active=True).annotate(
        question_count=Count("questions", filter=Q(questions__is_active=True))
    )
    history = student.attempts.select_related("assessment").order_by("-started_at")[:15]
    categories = [
        {"value": value, "label": label, "is_aptitude": value in Assessment.APTITUDE_CATEGORIES}
        for value, label in Assessment.Category.choices
    ]
    return render(
        request,
        "assessments/center.html",
        {
            "assessments": assessments,
            "history": history,
            "categories": categories,
        },
    )


@require_POST
@student_required
def start_attempt(request, pk):
    assessment = get_object_or_404(Assessment, pk=pk, is_active=True)
    student = request.user.student_profile
    if not assessment.questions.filter(is_active=True).exists():
        messages.error(request, "This assessment has no published questions yet.")
        return redirect("assessments:center")
    attempt = AssessmentAttempt.objects.create(student=student, assessment=assessment, started_at=timezone.now())
    return redirect("assessments:take", attempt_id=attempt.id)


@student_required
def take_attempt(request, attempt_id):
    attempt = get_object_or_404(AssessmentAttempt, pk=attempt_id, student=request.user.student_profile)
    if attempt.status != attempt.Status.IN_PROGRESS:
        return redirect("assessments:result", attempt_id=attempt.id)
    if timezone.now() >= attempt.deadline:
        attempt.status = attempt.Status.EXPIRED
        attempt.submitted_at = timezone.now()
        attempt.save()
        messages.error(request, "Time expired for this attempt.")
        return redirect("assessments:result", attempt_id=attempt.id)

    questions = list(attempt.assessment.questions.filter(is_active=True).prefetch_related("answers"))
    answers = {item.question_id: item for item in AssessmentAnswer.objects.filter(attempt=attempt)}
    if request.method == "POST":
        with transaction.atomic():
            for question in questions:
                selected = request.POST.get(f"question_{question.id}", "").upper()
                answer, _ = AssessmentAnswer.objects.get_or_create(attempt=attempt, question=question)
                answer.selected_choice = selected if selected in "ABCD" else ""
                answer.is_correct = answer.selected_choice == question.correct_choice
                answer.marked_for_review = f"review_{question.id}" in request.POST
                answer.save()
            attempt.status = AssessmentAttempt.Status.COMPLETED
            attempt.submitted_at = timezone.now()
            attempt.max_score = sum(question.marks for question in questions)
            attempt.score = sum(
                question.marks
                for question in questions
                if AssessmentAnswer.objects.get(attempt=attempt, question=question).is_correct
            )
            attempt.save()
        log_action(request.user, "ASSESSMENT_SUBMIT", "AssessmentAttempt", attempt.pk, request=request)
        return redirect("assessments:result", attempt_id=attempt.id)
    return render(
        request,
        "assessments/take.html",
        {
            "attempt": attempt,
            "questions": questions,
            "answers": answers,
            "seconds_left": attempt.time_remaining_seconds,
        },
    )


@student_required
def result(request, attempt_id):
    attempt = get_object_or_404(AssessmentAttempt, pk=attempt_id, student=request.user.student_profile)
    answers = AssessmentAnswer.objects.filter(attempt=attempt).select_related("question")
    return render(request, "assessments/result.html", {"attempt": attempt, "answers": answers})


@student_required
def assessment_analytics(request):
    student = request.user.student_profile
    attempts = student.attempts.filter(status=AssessmentAttempt.Status.COMPLETED).select_related("assessment")
    series = [
        {"label": item.assessment.title, "value": float(item.percentage)} for item in attempts.order_by("submitted_at")
    ]
    category_average = list(
        attempts.values("assessment__category").annotate(average=Avg("percentage"), total=Count("id"))
    )
    return render(
        request,
        "assessments/analytics.html",
        {"series": series, "category_average": category_average, "attempts": attempts},
    )


@admin_required
def manage(request, pk=None):
    assessment = get_object_or_404(Assessment, pk=pk) if pk else None
    form = AssessmentForm(request.POST or None, instance=assessment)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if not obj.pk:
            obj.created_by = request.user
        obj.save()
        log_action(request.user, "UPDATE" if assessment else "CREATE", "Assessment", obj.pk, request=request)
        messages.success(request, "Assessment saved.")
        return redirect("assessments:manage")
    return render(
        request,
        "assessments/manage.html",
        {
            "form": form,
            "assessments": Assessment.objects.all().order_by("category", "title"),
        },
    )


@admin_required
def question_manage(request, assessment_id, pk=None):
    assessment = get_object_or_404(Assessment, pk=assessment_id)
    question = get_object_or_404(Question, pk=pk, assessment=assessment) if pk else None
    form = QuestionForm(request.POST or None, instance=question)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.assessment = assessment
        obj.save()
        messages.success(request, "Question saved.")
        return redirect("assessments:questions", assessment_id=assessment.id)
    return render(
        request,
        "assessments/questions.html",
        {
            "form": form,
            "assessment": assessment,
            "questions": assessment.questions.all(),
        },
    )


@require_POST
@admin_required
def question_delete(request, assessment_id, pk):
    question = get_object_or_404(Question, pk=pk, assessment_id=assessment_id)
    question.delete()
    messages.success(request, "Question deleted.")
    return redirect("assessments:questions", assessment_id=assessment_id)
