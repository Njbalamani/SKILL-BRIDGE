"""Question bank, timed assessments and answer evaluation models."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


def correct_choices():
    return [("A", "A"), ("B", "B"), ("C", "C"), ("D", "D")]


class Assessment(TimeStampedModel):
    class Category(models.TextChoices):
        QUANTITATIVE = "quantitative", "Quantitative Aptitude"
        LOGICAL = "logical", "Logical Reasoning"
        VERBAL = "verbal", "Verbal Ability"
        ANALYTICAL = "analytical", "Analytical Thinking"
        PYTHON = "python", "Python"
        JAVA = "java", "Java"
        SQL = "sql", "SQL"
        DSA = "dsa", "Data Structures and Algorithms"
        DBMS = "dbms", "DBMS"
        OS = "os", "Operating Systems"
        NETWORKS = "networks", "Computer Networks"

    APTITUDE_CATEGORIES = {"quantitative", "logical", "verbal", "analytical"}

    title = models.CharField(max_length=180)
    category = models.CharField(max_length=30, choices=Category.choices, db_index=True)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveSmallIntegerField(default=20)
    passing_score = models.PositiveSmallIntegerField(default=60)
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assessments_created"
    )

    class Meta:
        ordering = ["category", "title"]
        indexes = [models.Index(fields=["category", "is_active"])]

    def clean(self):
        if self.duration_minutes < 1 or self.duration_minutes > 240:
            raise ValidationError({"duration_minutes": "Duration must be between 1 and 240 minutes."})
        if not 0 <= self.passing_score <= 100:
            raise ValidationError({"passing_score": "Passing score must be between 0 and 100."})

    @property
    def is_aptitude(self):
        return self.category in self.APTITUDE_CATEGORIES

    def __str__(self):
        return self.title


class Question(TimeStampedModel):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    option_a = models.CharField(max_length=300)
    option_b = models.CharField(max_length=300)
    option_c = models.CharField(max_length=300)
    option_d = models.CharField(max_length=300)
    correct_choice = models.CharField(max_length=1, choices=[("A", "A"), ("B", "B"), ("C", "C"), ("D", "D")])
    explanation = models.TextField(blank=True)
    marks = models.PositiveSmallIntegerField(default=1)
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        indexes = [models.Index(fields=["assessment", "is_active"])]

    def clean(self):
        options = [self.option_a, self.option_b, self.option_c, self.option_d]
        if any(not o.strip() for o in options):
            raise ValidationError("All four options are required.")
        if len(set(o.strip().lower() for o in options)) != 4:
            raise ValidationError("Answer options must be distinct.")
        if self.correct_choice not in "ABCD":
            raise ValidationError({"correct_choice": "Choose A, B, C or D."})

    def correct_text(self):
        return {"A": self.option_a, "B": self.option_b, "C": self.option_c, "D": self.option_d}.get(
            self.correct_choice, ""
        )

    def __str__(self):
        return self.text[:80]


class AssessmentAttempt(TimeStampedModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        EXPIRED = "expired", "Expired"

    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="attempts")
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS, db_index=True)
    started_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(blank=True, null=True)
    deadline = models.DateTimeField()
    score = models.PositiveIntegerField(default=0)
    max_score = models.PositiveIntegerField(default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    passed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["student", "status"]), models.Index(fields=["assessment", "percentage"])]

    def save(self, *args, **kwargs):
        if not self.deadline:
            self.deadline = self.started_at + timezone.timedelta(minutes=self.assessment.duration_minutes)
        if self.status == self.Status.COMPLETED and self.max_score:
            self.percentage = round(self.score * 100 / self.max_score, 2)
            self.passed = self.percentage >= self.assessment.passing_score
        return super().save(*args, **kwargs)

    @property
    def time_remaining_seconds(self):
        return max(0, int((self.deadline - timezone.now()).total_seconds()))

    def __str__(self):
        return f"{self.student} - {self.assessment} ({self.percentage}%)"


class AssessmentAnswer(models.Model):
    attempt = models.ForeignKey(AssessmentAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    selected_choice = models.CharField(
        max_length=1, choices=[("A", "A"), ("B", "B"), ("C", "C"), ("D", "D")], blank=True
    )
    is_correct = models.BooleanField(default=False)
    marked_for_review = models.BooleanField(default=False)
    answered_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["attempt", "question"], name="uniq_attempt_question")]

    def __str__(self):
        return f"{self.attempt} / {self.question_id}"
