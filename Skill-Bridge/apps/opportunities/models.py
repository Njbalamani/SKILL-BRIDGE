"""Job, internship and application tracking models."""

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone

from apps.core.models import Skill, TimeStampedModel


class OpportunityBase(TimeStampedModel):
    class WorkMode(models.TextChoices):
        ONSITE = "onsite", "On-site"
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"

    title = models.CharField(max_length=180)
    company = models.CharField(max_length=180)
    location = models.CharField(max_length=150)
    work_mode = models.CharField(max_length=20, choices=WorkMode.choices, default=WorkMode.ONSITE, db_index=True)
    description = models.TextField(blank=True)
    requirements = models.TextField(blank=True)
    skills = models.ManyToManyField(Skill, related_name="%(class)ss", blank=True)
    deadline = models.DateField(blank=True, null=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="posted_%(class)ss"
    )
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} at {self.company}"


class Job(OpportunityBase):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"

    employment_type = models.CharField(
        max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME, db_index=True
    )
    salary_min = models.PositiveIntegerField(blank=True, null=True, help_text="Annual salary in INR")
    salary_max = models.PositiveIntegerField(blank=True, null=True)
    experience_years = models.PositiveSmallIntegerField(default=0)

    class Meta(OpportunityBase.Meta):
        indexes = [models.Index(fields=["is_active", "employment_type"]), models.Index(fields=["company", "title"])]


class Internship(OpportunityBase):
    stipend = models.PositiveIntegerField(blank=True, null=True, help_text="Monthly stipend in INR")
    duration_months = models.PositiveSmallIntegerField(default=3)
    is_paid = models.BooleanField(default=True)

    class Meta(OpportunityBase.Meta):
        indexes = [models.Index(fields=["is_active", "is_paid"]), models.Index(fields=["company", "title"])]


class JobApplication(TimeStampedModel):
    class Status(models.TextChoices):
        INTERESTED = "interested", "Interested"
        APPLIED = "applied", "Applied"
        ASSESSMENT = "assessment", "Assessment"
        INTERVIEW = "interview", "Interview"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"

    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="applications")
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    opportunity = GenericForeignKey("content_type", "object_id")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INTERESTED, db_index=True)
    application_date = models.DateField(blank=True, null=True)
    resume = models.ForeignKey(
        "students.Resume", on_delete=models.SET_NULL, null=True, blank=True, related_name="applications"
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["student", "status"]), models.Index(fields=["content_type", "object_id"])]
        constraints = [
            models.UniqueConstraint(fields=["student", "content_type", "object_id"], name="uniq_student_opportunity")
        ]

    def clean(self):
        if self.status == self.Status.APPLIED and not self.application_date:
            self.application_date = timezone.localdate()

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    @property
    def opportunity_title(self):
        return str(self.opportunity) if self.opportunity else "Removed opportunity"

    def __str__(self):
        return f"{self.student} - {self.opportunity_title} ({self.status})"


class SavedOpportunity(TimeStampedModel):
    student = models.ForeignKey("students.StudentProfile", on_delete=models.CASCADE, related_name="saved_opportunities")
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    opportunity = GenericForeignKey("content_type", "object_id")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["student", "content_type", "object_id"], name="uniq_saved_opportunity")
        ]

    def __str__(self):
        return f"{self.student} saved {self.opportunity}"
