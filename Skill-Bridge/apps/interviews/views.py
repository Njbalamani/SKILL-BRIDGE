"""Mock interview practice, AI feedback and mentor verification."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.decorators import mentor_required, student_required
from apps.core.services.ai import generate_interview_feedback, generate_practice_questions
from apps.core.services.audit import log_action

from .forms import InterviewFeedbackForm, InterviewPracticeForm, QuestionGenerateForm
from .models import InterviewQuestion, InterviewSession


@student_required
def question_bank(request):
    category = request.GET.get("category", "")
    domain = request.GET.get("domain", "")
    questions = InterviewQuestion.objects.filter(is_active=True)
    if category:
        questions = questions.filter(category=category)
    if domain:
        questions = questions.filter(domain__icontains=domain)
    sessions = request.user.student_profile.interview_sessions.select_related("question").order_by("-created_at")[:10]
    return render(
        request,
        "interviews/bank.html",
        {
            "questions": questions,
            "sessions": sessions,
            "category": category,
            "domain": domain,
        },
    )


@student_required
def practice(request, pk=None):
    question = get_object_or_404(InterviewQuestion, pk=pk, is_active=True) if pk else None
    form = InterviewPracticeForm(request.POST or None)
    session = None
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        feedback = generate_interview_feedback(
            question.question if question else data["prompt"],
            data["answer_text"],
            data["role_context"],
        )
        session = InterviewSession.objects.create(
            student=request.user.student_profile,
            question=question,
            prompt="" if question else data["prompt"],
            answer_text=data["answer_text"],
            ai_feedback=feedback,
            score=feedback["score"],
            feedback_type=InterviewSession.FeedbackType.AI,
            duration_seconds=data["duration_seconds"],
        )
        log_action(request.user, "INTERVIEW_PRACTICE", "InterviewSession", session.pk, request=request)
        messages.success(request, f"Practice feedback generated using the {feedback['engine']} engine.")
        return redirect("interviews:feedback", session_id=session.id)
    return render(request, "interviews/practice.html", {"question": question, "form": form})


@student_required
def feedback_detail(request, session_id):
    session = get_object_or_404(InterviewSession, pk=session_id, student=request.user.student_profile)
    return render(request, "interviews/feedback.html", {"session": session})


@student_required
def generate_questions(request):
    form = QuestionGenerateForm(request.POST or None)
    created = []
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        items = generate_practice_questions(data["category"], data["domain"], data["role"], data["count"])
        for item in items:
            question = InterviewQuestion.objects.create(
                question=item["question"],
                category=data["category"],
                domain=data["domain"],
                role=data["role"],
                difficulty=item["difficulty"],
                sample_answer=item["sample_answer"],
                tips=item["tips"],
                is_ai_generated=item["engine"] == "gemini",
                created_by=request.user,
            )
            created.append(question)
        log_action(request.user, "AI_QUESTION_GENERATION", "InterviewQuestion", len(created), request=request)
        engines = {item["engine"] for item in items}
        engine_label = "Gemini" if engines == {"gemini"} else "built-in question bank"
        messages.success(request, f"Created {len(created)} practice question(s) using the {engine_label}.")
        return redirect("interviews:bank")
    return render(request, "interviews/generate.html", {"form": form})


@student_required
def performance(request):
    sessions = request.user.student_profile.interview_sessions.order_by("created_at")
    series = [{"label": s.created_at.strftime("%d %b"), "value": s.score or 0} for s in sessions]
    average = round(sum(s.score or 0 for s in sessions) / len(sessions)) if sessions else 0
    return render(request, "interviews/performance.html", {"sessions": sessions, "series": series, "average": average})


@mentor_required
def review_sessions(request):
    mentor = request.user.mentor_profile
    student_ids = mentor.assignments.filter(status="active").values_list("student_id", flat=True)
    sessions = (
        InterviewSession.objects.filter(student_id__in=student_ids)
        .select_related("student", "question")
        .order_by("-created_at")
    )
    return render(request, "interviews/review.html", {"sessions": sessions})


@require_POST
@mentor_required
def verify_feedback(request, pk):
    session = get_object_or_404(InterviewSession, pk=pk)
    mentor = request.user.mentor_profile
    if not mentor.assignments.filter(student=session.student, status="active").exists():
        messages.error(request, "You are not assigned to this student.")
        return redirect("interviews:review")
    form = InterviewFeedbackForm(request.POST)
    if form.is_valid():
        session.score = form.cleaned_data["score"]
        session.recruiter_feedback = form.cleaned_data["feedback"]
        session.feedback_type = InterviewSession.FeedbackType.VERIFIED
        session.reviewed_by = request.user
        session.save()
        log_action(request.user, "REVIEW", "InterviewSession", session.pk, "Verified mentor evaluation", request)
        messages.success(request, "Verified evaluation recorded.")
    return redirect("interviews:review")
