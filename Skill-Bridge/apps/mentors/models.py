"""Mentor-student assignment, tasks, guidance and session models."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class MentorAssignment(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        PAUSED = "paused", "Paused"

    mentor = models.ForeignKey("students.MentorProfile", on_delete=models.CASCADE, related_name="assignments")
    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="mentor_assignments")
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assignments_made"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["mentor", "student"], name="uniq_mentor_student")]
        indexes = [models.Index(fields=["mentor", "status"])]

    def __str__(self):
        return f"{self.mentor} -> {self.student}"


class MentorTask(TimeStampedModel):
    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    mentor = models.ForeignKey("students.MentorProfile", on_delete=models.CASCADE, related_name="tasks_created")
    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="mentor_tasks")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    due_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ASSIGNED, db_index=True)
    student_remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["due_date", "created_at"]

    def __str__(self):
        return self.title


class MentorFeedback(TimeStampedModel):
    mentor = models.ForeignKey("students.MentorProfile", on_delete=models.CASCADE, related_name="feedback_given")
    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="mentor_feedback")
    task = models.ForeignKey(MentorTask, on_delete=models.SET_NULL, null=True, blank=True, related_name="feedback")
    rating = models.PositiveSmallIntegerField(default=3)
    strengths = models.TextField(blank=True)
    areas_to_improve = models.TextField(blank=True)
    comments = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "created_at"])]

    def clean(self):
        if not 1 <= self.rating <= 5:
            raise ValidationError({"rating": "Rating must be between 1 and 5."})

    def __str__(self):
        return f"Feedback for {self.student} by {self.mentor}"


class MentoringSession(TimeStampedModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    mentor = models.ForeignKey("students.MentorProfile", on_delete=models.CASCADE, related_name="sessions")
    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="mentoring_sessions")
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    topic = models.CharField(max_length=180, blank=True)
    meeting_link = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["scheduled_at"]
        indexes = [models.Index(fields=["mentor", "scheduled_at"])]

    def clean(self):
        if self.scheduled_at and self.scheduled_at < timezone.now() and self.status == self.Status.SCHEDULED:
            raise ValidationError({"scheduled_at": "A new session must be in the future."})
        if not 15 <= self.duration_minutes <= 180:
            raise ValidationError({"duration_minutes": "Duration must be between 15 and 180 minutes."})

    def __str__(self):
        return f"{self.mentor} with {self.student} at {self.scheduled_at:%d %b %Y %H:%M}"
