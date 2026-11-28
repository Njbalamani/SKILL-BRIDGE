"""Mock interview question bank, practice sessions and feedback."""

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class InterviewQuestion(TimeStampedModel):
    class Category(models.TextChoices):
        TECHNICAL = "technical", "Technical"
        HR = "hr", "HR / Behavioral"
        DOMAIN = "domain", "Domain specific"

    question = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, db_index=True)
    domain = models.CharField(max_length=120, blank=True, db_index=True)
    role = models.CharField(max_length=150, blank=True)
    difficulty = models.CharField(
        max_length=10, choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")], default="medium"
    )
    sample_answer = models.TextField(blank=True)
    tips = models.TextField(blank=True)
    is_ai_generated = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interview_questions_created",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "domain", "id"]
        indexes = [models.Index(fields=["category", "domain"])]

    def __str__(self):
        return self.question[:90]


class InterviewSession(TimeStampedModel):
    class FeedbackType(models.TextChoices):
        AI = "ai", "AI-generated feedback"
        VERIFIED = "verified", "Verified mentor/recruiter evaluation"
        SELF = "self", "Self assessment"

    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="interview_sessions")
    question = models.ForeignKey(
        InterviewQuestion, on_delete=models.SET_NULL, null=True, blank=True, related_name="sessions"
    )
    prompt = models.TextField(blank=True, help_text="Question text for AI-generated or custom practice prompts")
    answer_text = models.TextField(blank=True)
    ai_feedback = models.JSONField(default=dict, blank=True)
    score = models.PositiveSmallIntegerField(blank=True, null=True)
    feedback_type = models.CharField(max_length=20, choices=FeedbackType.choices, default=FeedbackType.AI)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="interview_reviews"
    )
    recruiter_feedback = models.TextField(blank=True)
    duration_seconds = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "feedback_type"])]

    def clean(self):
        if self.score is not None and not 0 <= self.score <= 100:
            from django.core.exceptions import ValidationError

            raise ValidationError({"score": "Score must be between 0 and 100."})

    @property
    def question_text(self):
        return self.question.question if self.question else self.prompt

    def __str__(self):
        return f"{self.student}: {self.question_text[:60]}"
