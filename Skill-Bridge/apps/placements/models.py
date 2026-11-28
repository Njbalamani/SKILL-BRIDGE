"""Placement officer profiles and eligibility records."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel


class PlacementOfficerProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="placement_profile")
    designation = models.CharField(max_length=120, blank=True)
    department = models.CharField(max_length=120, blank=True)
    contact_number = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["user__full_name"]

    def __str__(self):
        return self.user.full_name


class PlacementEligibility(TimeStampedModel):
    student = models.OneToOneField("students.StudentProfile", on_delete=models.CASCADE, related_name="eligibility")
    is_eligible = models.BooleanField(default=False, db_index=True)
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    min_skill_score = models.PositiveSmallIntegerField(default=0)
    min_assessment_score = models.PositiveSmallIntegerField(default=0)
    reason = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="eligibility_reviews"
    )

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["is_eligible"])]

    def clean(self):
        if not 0 <= self.min_assessment_score <= 100 or not 0 <= self.min_skill_score <= 100:
            raise ValidationError("Thresholds must be between 0 and 100.")

    def __str__(self):
        return f"{self.student}: {'eligible' if self.is_eligible else 'not eligible'}"
