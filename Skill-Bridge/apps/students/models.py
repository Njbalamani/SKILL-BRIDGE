"""Student-domain models: profiles, skills, career, resume and roadmaps."""

import os

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import Skill, TimeStampedModel


def resume_upload_path(instance, filename):
    safe = os.path.basename(filename).replace(" ", "_")
    return f"resumes/user_{instance.student.user_id}/{timezone.now().strftime('%Y%m%d%H%M%S')}_{safe}"


class StudentProfile(TimeStampedModel):
    class Status(models.TextChoices):
        SEEKING = "seeking", "Actively seeking"
        OPEN = "open", "Open to offers"
        PLACED = "placed", "Placed"
        NOT_LOOKING = "not_looking", "Not looking"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_profile")
    student_id = models.CharField(max_length=40, unique=True, blank=True, null=True)
    department = models.CharField(max_length=120, blank=True)
    graduation_year = models.PositiveIntegerField(blank=True, null=True)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    bio = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    career_interests = models.TextField(blank=True, help_text="Comma separated domains or roles of interest")
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SEEKING, db_index=True)

    class Meta:
        ordering = ["user__full_name"]
        indexes = [models.Index(fields=["department", "graduation_year"])]

    def __str__(self):
        return self.user.full_name

    def clean(self):
        if self.cgpa is not None and not (0 <= float(self.cgpa) <= 10):
            raise ValidationError({"cgpa": "CGPA must be between 0 and 10."})
        if self.graduation_year and not (1980 <= self.graduation_year <= 2100):
            raise ValidationError({"graduation_year": "Enter a realistic graduation year."})


class MentorProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mentor_profile")
    title = models.CharField(max_length=120, blank=True)
    organisation = models.CharField(max_length=150, blank=True)
    expertise = models.ManyToManyField(Skill, related_name="mentors", blank=True)
    years_experience = models.PositiveSmallIntegerField(default=0)
    bio = models.TextField(blank=True)
    availability = models.CharField(max_length=120, blank=True)
    max_students = models.PositiveSmallIntegerField(default=10)

    class Meta:
        ordering = ["user__full_name"]

    def __str__(self):
        return self.user.full_name

    def clean(self):
        if self.max_students < 1:
            raise ValidationError({"max_students": "A mentor must accept at least one student."})


class StudentSkill(TimeStampedModel):
    class Level(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"
        EXPERT = "expert", "Expert"

    LEVEL_SCORES = {Level.BEGINNER: 30, Level.INTERMEDIATE: 60, Level.ADVANCED: 85, Level.EXPERT: 95}

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="student_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="student_skills")
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.BEGINNER, db_index=True)
    confidence = models.PositiveSmallIntegerField(default=50)
    years_experience = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    evidence = models.TextField(blank=True)
    mentor_verified = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "skill"], name="uniq_student_skill")]
        ordering = ["skill__name"]
        indexes = [models.Index(fields=["student", "level"])]

    def clean(self):
        if not 0 <= self.confidence <= 100:
            raise ValidationError({"confidence": "Confidence must be between 0 and 100."})

    @property
    def score(self):
        return min(100, round(self.LEVEL_SCORES.get(self.level, 30) * (0.7 + 0.3 * self.confidence / 100)))

    def __str__(self):
        return f"{self.student} - {self.skill} ({self.level})"


class CareerGoal(TimeStampedModel):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="career_goals")
    target_role = models.CharField(max_length=150)
    domain = models.CharField(max_length=120, blank=True)
    target_company = models.CharField(max_length=150, blank=True)
    target_date = models.DateField(blank=True, null=True)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "target_role"])]

    def __str__(self):
        return f"{self.student}: {self.target_role}"


class Project(TimeStampedModel):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="projects")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    technologies = models.CharField(max_length=300, blank=True)
    project_url = models.URLField(blank=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.title


class Certification(TimeStampedModel):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="certifications")
    name = models.CharField(max_length=180)
    issuer = models.CharField(max_length=150, blank=True)
    issue_date = models.DateField(blank=True, null=True)
    credential_id = models.CharField(max_length=120, blank=True)
    credential_url = models.URLField(blank=True)

    class Meta:
        ordering = ["-issue_date"]

    def __str__(self):
        return self.name


class LearningTask(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="learning_tasks")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    due_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    skill = models.ForeignKey(Skill, on_delete=models.SET_NULL, null=True, blank=True, related_name="learning_tasks")

    class Meta:
        ordering = ["due_date", "created_at"]

    def __str__(self):
        return self.title


class SkillAssessmentResult(TimeStampedModel):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="skill_assessments")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="assessment_results")
    score_percent = models.PositiveSmallIntegerField()
    level = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)
    taken_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-taken_at"]
        indexes = [models.Index(fields=["student", "taken_at"])]

    def clean(self):
        if not 0 <= self.score_percent <= 100:
            raise ValidationError({"score_percent": "Score must be between 0 and 100."})

    def __str__(self):
        return f"{self.skill.name}: {self.score_percent}%"


class Resume(TimeStampedModel):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="resumes")
    file = models.FileField(upload_to=resume_upload_path)
    original_name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_name


class ResumeAnalysis(TimeStampedModel):
    class Engine(models.TextChoices):
        GEMINI = "gemini", "Google Gemini"
        FALLBACK = "fallback", "Rule-based fallback"

    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name="analyses")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="resume_analyses")
    job_role = models.CharField(max_length=150, blank=True)
    job_description = models.TextField(blank=True)
    completeness_score = models.PositiveSmallIntegerField(default=0)
    compatibility_score = models.PositiveSmallIntegerField(blank=True, null=True)
    detected_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    missing_sections = models.JSONField(default=list)
    suggestions = models.JSONField(default=list)
    grammar_issues = models.JSONField(default=list)
    summary = models.TextField(blank=True)
    engine = models.CharField(max_length=20, choices=Engine.choices, default=Engine.FALLBACK)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "created_at"])]

    def clean(self):
        if not 0 <= self.completeness_score <= 100:
            raise ValidationError({"completeness_score": "Score must be between 0 and 100."})

    def __str__(self):
        return f"Analysis of {self.resume.original_name}"


class SkillGapAnalysis(TimeStampedModel):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="skill_gap_analyses")
    target_role = models.CharField(max_length=150)
    domain = models.CharField(max_length=120, blank=True)
    current_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    weak_skills = models.JSONField(default=list)
    priorities = models.JSONField(default=list)
    weekly_plan = models.JSONField(default=list)
    recommended_courses = models.JSONField(default=list)
    suggestions = models.JSONField(default=list)
    readiness_score = models.PositiveSmallIntegerField(default=0)
    skill_coverage_percent = models.PositiveSmallIntegerField(default=0)
    summary = models.TextField(blank=True)
    engine = models.CharField(max_length=20, default="fallback")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "target_role"])]

    def __str__(self):
        return f"Skill gap: {self.student} - {self.target_role}"


class CareerRoadmap(TimeStampedModel):
    class Experience(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        PAUSED = "paused", "Paused"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="roadmaps")
    goal = models.ForeignKey(CareerGoal, on_delete=models.SET_NULL, null=True, blank=True, related_name="roadmaps")
    domain = models.CharField(max_length=120)
    target_role = models.CharField(max_length=150)
    experience_level = models.CharField(max_length=20, choices=Experience.choices, default=Experience.BEGINNER)
    hours_per_day = models.PositiveSmallIntegerField(default=2)
    duration_weeks = models.PositiveSmallIntegerField(default=8)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    summary = models.TextField(blank=True)
    engine = models.CharField(max_length=20, default="fallback")
    start_date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "status"])]

    def clean(self):
        if not 1 <= self.hours_per_day <= 12:
            raise ValidationError({"hours_per_day": "Hours per day must be between 1 and 12."})
        if not 1 <= self.duration_weeks <= 52:
            raise ValidationError({"duration_weeks": "Duration must be between 1 and 52 weeks."})

    @property
    def progress_percent(self):
        tasks = self.tasks.count()
        if not tasks:
            return 0
        return round(self.tasks.filter(is_completed=True).count() * 100 / tasks)

    def __str__(self):
        return f"{self.target_role} roadmap"


class RoadmapTask(TimeStampedModel):
    class Category(models.TextChoices):
        TECHNICAL = "technical", "Technical topic"
        PRACTICAL = "practical", "Practical assignment"
        PROJECT = "project", "Mini project"
        INTERVIEW = "interview", "Interview preparation"
        MILESTONE = "milestone", "Milestone"

    roadmap = models.ForeignKey(CareerRoadmap, on_delete=models.CASCADE, related_name="tasks")
    week = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.TECHNICAL)
    is_completed = models.BooleanField(default=False, db_index=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["week", "category", "id"]
        indexes = [models.Index(fields=["roadmap", "is_completed"])]

    def save(self, *args, **kwargs):
        if self.is_completed and not self.completed_at:
            self.completed_at = timezone.now()
        elif not self.is_completed:
            self.completed_at = None
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title
