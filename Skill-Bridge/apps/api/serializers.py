"""Serializers for every major SkillBridge module."""

from django.contrib.auth import get_user_model
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers

from apps.accounts.models import Role
from apps.assessments.models import Assessment, AssessmentAnswer, AssessmentAttempt, Question
from apps.core.models import AuditLog, Course, Enrollment, Notification, Skill
from apps.interviews.models import InterviewQuestion, InterviewSession
from apps.mentors.models import MentorAssignment, MentorFeedback, MentoringSession, MentorTask
from apps.opportunities.models import Internship, Job, JobApplication, SavedOpportunity
from apps.placements.models import PlacementEligibility, PlacementOfficerProfile
from apps.students.models import (
    CareerGoal,
    CareerRoadmap,
    Certification,
    LearningTask,
    MentorProfile,
    Project,
    Resume,
    ResumeAnalysis,
    RoadmapTask,
    SkillAssessmentResult,
    SkillGapAnalysis,
    StudentProfile,
    StudentSkill,
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "department", "phone", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=9)
    role = serializers.ChoiceField(choices=[(Role.STUDENT, "Student"), (Role.MENTOR, "Mentor")], default=Role.STUDENT)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "department", "phone", "password"]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value.lower()

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class StudentProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "email",
            "full_name",
            "student_id",
            "department",
            "graduation_year",
            "cgpa",
            "bio",
            "city",
            "career_interests",
            "linkedin_url",
            "github_url",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "student_id", "created_at", "updated_at"]


class MentorProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = MentorProfile
        fields = [
            "id",
            "email",
            "full_name",
            "title",
            "organisation",
            "expertise",
            "years_experience",
            "bio",
            "availability",
            "max_students",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PlacementOfficerProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = PlacementOfficerProfile
        fields = ["id", "email", "designation", "department", "contact_number"]
        read_only_fields = ["id"]


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "slug", "category", "description", "created_at"]
        read_only_fields = ["id", "created_at"]


class StudentSkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)
    score = serializers.IntegerField(read_only=True)

    class Meta:
        model = StudentSkill
        fields = [
            "id",
            "skill",
            "skill_name",
            "level",
            "confidence",
            "years_experience",
            "evidence",
            "mentor_verified",
            "score",
            "updated_at",
        ]
        read_only_fields = ["id", "mentor_verified", "updated_at"]

    def validate(self, attrs):
        if not attrs.get("skill") and not self.instance:
            raise serializers.ValidationError("A skill is required.")
        if not 0 <= attrs.get("confidence", self.instance.confidence if self.instance else 50) <= 100:
            raise serializers.ValidationError("Confidence must be between 0 and 100.")
        return attrs


class CourseSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)
    skill_ids = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), many=True, write_only=True, source="skills", required=False
    )

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "provider",
            "domain",
            "description",
            "level",
            "duration_hours",
            "external_url",
            "skills",
            "skill_ids",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "course",
            "course_title",
            "status",
            "progress_percent",
            "started_at",
            "completed_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_at", "completed_at"]


class CareerGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = CareerGoal
        fields = ["id", "target_role", "domain", "target_company", "target_date", "priority", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]


class RoadmapTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoadmapTask
        fields = ["id", "week", "title", "description", "category", "is_completed", "completed_at"]
        read_only_fields = ["id", "completed_at"]


class CareerRoadmapSerializer(serializers.ModelSerializer):
    tasks = RoadmapTaskSerializer(many=True, read_only=True)
    progress_percent = serializers.IntegerField(read_only=True)

    class Meta:
        model = CareerRoadmap
        fields = [
            "id",
            "goal",
            "domain",
            "target_role",
            "experience_level",
            "hours_per_day",
            "duration_weeks",
            "status",
            "summary",
            "engine",
            "start_date",
            "progress_percent",
            "tasks",
            "created_at",
        ]
        read_only_fields = ["id", "summary", "engine", "progress_percent", "tasks", "created_at"]


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "title",
            "description",
            "technologies",
            "project_url",
            "start_date",
            "end_date",
            "is_featured",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certification
        fields = ["id", "name", "issuer", "issue_date", "credential_id", "credential_url", "created_at"]
        read_only_fields = ["id", "created_at"]


class LearningTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningTask
        fields = ["id", "title", "description", "due_date", "status", "skill", "created_at"]
        read_only_fields = ["id", "created_at"]


class SkillAssessmentResultSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = SkillAssessmentResult
        fields = ["id", "skill", "skill_name", "score_percent", "level", "notes", "taken_at"]
        read_only_fields = ["id", "taken_at"]


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = ["id", "file", "original_name", "is_active", "created_at"]
        read_only_fields = ["id", "original_name", "created_at"]


class ResumeAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeAnalysis
        fields = [
            "id",
            "resume",
            "job_role",
            "completeness_score",
            "compatibility_score",
            "detected_skills",
            "missing_skills",
            "missing_sections",
            "suggestions",
            "grammar_issues",
            "summary",
            "engine",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SkillGapAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillGapAnalysis
        fields = [
            "id",
            "target_role",
            "domain",
            "current_skills",
            "missing_skills",
            "weak_skills",
            "priorities",
            "weekly_plan",
            "recommended_courses",
            "suggestions",
            "readiness_score",
            "skill_coverage_percent",
            "summary",
            "engine",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class JobSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)
    skill_ids = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), many=True, write_only=True, source="skills", required=False
    )

    class Meta:
        model = Job
        fields = [
            "id",
            "title",
            "company",
            "location",
            "work_mode",
            "employment_type",
            "salary_min",
            "salary_max",
            "experience_years",
            "description",
            "requirements",
            "skills",
            "skill_ids",
            "deadline",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class InternshipSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)
    skill_ids = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), many=True, write_only=True, source="skills", required=False
    )

    class Meta:
        model = Internship
        fields = [
            "id",
            "title",
            "company",
            "location",
            "work_mode",
            "stipend",
            "duration_months",
            "is_paid",
            "description",
            "requirements",
            "skills",
            "skill_ids",
            "deadline",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class JobApplicationSerializer(serializers.ModelSerializer):
    opportunity_title = serializers.CharField(read_only=True)
    opportunity_type = serializers.CharField(source="content_type.model", read_only=True)
    status = serializers.ChoiceField(choices=JobApplication.Status.choices, required=False)

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "opportunity_title",
            "opportunity_type",
            "object_id",
            "status",
            "application_date",
            "resume",
            "notes",
            "updated_at",
        ]
        read_only_fields = ["id", "opportunity_title", "opportunity_type", "application_date", "updated_at"]

    def validate(self, attrs):
        if self.instance is None:
            content_type = self.context.get("content_type")
            if content_type not in {"job", "internship"}:
                raise serializers.ValidationError("content_type must be 'job' or 'internship'.")
            model = Job if content_type == "job" else Internship
            if not model.objects.filter(pk=attrs.get("object_id")).exists():
                raise serializers.ValidationError("Opportunity not found.")
        return attrs


class SavedOpportunitySerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedOpportunity
        fields = ["id", "content_type", "object_id", "created_at"]
        read_only_fields = ["id", "created_at"]


class QuestionSerializer(serializers.ModelSerializer):
    correct_text = serializers.CharField(read_only=True)

    class Meta:
        model = Question
        fields = [
            "id",
            "text",
            "option_a",
            "option_b",
            "option_c",
            "option_d",
            "correct_choice",
            "correct_text",
            "explanation",
            "marks",
            "difficulty",
            "order",
            "is_active",
        ]
        read_only_fields = ["id", "correct_text"]


class AssessmentSerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField(read_only=True)
    is_aptitude = serializers.BooleanField(read_only=True)

    class Meta:
        model = Assessment
        fields = [
            "id",
            "title",
            "category",
            "description",
            "duration_minutes",
            "passing_score",
            "is_active",
            "question_count",
            "is_aptitude",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class AssessmentAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentAnswer
        fields = ["id", "question", "selected_choice", "is_correct", "marked_for_review", "answered_at"]
        read_only_fields = ["id", "is_correct", "answered_at"]


class AssessmentAttemptSerializer(serializers.ModelSerializer):
    assessment_title = serializers.CharField(source="assessment.title", read_only=True)
    answers = AssessmentAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = AssessmentAttempt
        fields = [
            "id",
            "assessment",
            "assessment_title",
            "status",
            "started_at",
            "submitted_at",
            "deadline",
            "score",
            "max_score",
            "percentage",
            "passed",
            "answers",
        ]
        read_only_fields = [
            "id",
            "started_at",
            "submitted_at",
            "deadline",
            "score",
            "max_score",
            "percentage",
            "passed",
            "answers",
        ]


class InterviewQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewQuestion
        fields = [
            "id",
            "question",
            "category",
            "domain",
            "role",
            "difficulty",
            "sample_answer",
            "tips",
            "is_ai_generated",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "is_ai_generated", "created_at"]


class InterviewSessionSerializer(serializers.ModelSerializer):
    question_text = serializers.CharField(read_only=True)

    class Meta:
        model = InterviewSession
        fields = [
            "id",
            "question",
            "prompt",
            "question_text",
            "answer_text",
            "ai_feedback",
            "score",
            "feedback_type",
            "recruiter_feedback",
            "reviewed_by",
            "duration_seconds",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "question_text",
            "ai_feedback",
            "score",
            "feedback_type",
            "recruiter_feedback",
            "reviewed_by",
            "created_at",
        ]


class MentorAssignmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    mentor_name = serializers.CharField(source="mentor.user.full_name", read_only=True)

    class Meta:
        model = MentorAssignment
        fields = ["id", "mentor", "student", "student_name", "mentor_name", "status", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]


class MentorTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = MentorTask
        fields = ["id", "student", "title", "description", "due_date", "status", "student_remarks", "created_at"]
        read_only_fields = ["id", "created_at"]


class MentorFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = MentorFeedback
        fields = ["id", "student", "task", "rating", "strengths", "areas_to_improve", "comments", "created_at"]
        read_only_fields = ["id", "created_at"]


class MentoringSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MentoringSession
        fields = [
            "id",
            "student",
            "scheduled_at",
            "duration_minutes",
            "topic",
            "meeting_link",
            "status",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PlacementEligibilitySerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)

    class Meta:
        model = PlacementEligibility
        fields = [
            "id",
            "student",
            "student_name",
            "is_eligible",
            "min_cgpa",
            "min_skill_score",
            "min_assessment_score",
            "reason",
            "reviewed_by",
            "updated_at",
        ]
        read_only_fields = ["id", "student_name", "reviewed_by", "updated_at"]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "kind", "link", "is_read", "created_at"]
        read_only_fields = ["id", "created_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True, allow_null=True)

    class Meta:
        model = AuditLog
        fields = ["id", "user_email", "action", "resource", "object_id", "description", "ip_address", "created_at"]
        read_only_fields = ["id", "created_at"]


GapAnalysisRequestSerializer = inline_serializer(
    name="GapAnalysisRequest",
    fields={
        "target_role": serializers.CharField(),
        "domain": serializers.CharField(required=False, allow_blank=True),
    },
)

RoadmapRequestSerializer = inline_serializer(
    name="RoadmapRequest",
    fields={
        "target_role": serializers.CharField(),
        "domain": serializers.CharField(required=False, allow_blank=True),
        "experience_level": serializers.CharField(required=False),
        "hours_per_day": serializers.IntegerField(required=False),
        "duration_weeks": serializers.IntegerField(required=False),
        "goal": serializers.IntegerField(required=False, allow_null=True),
    },
)

ResumeAnalysisRequestSerializer = inline_serializer(
    name="ResumeAnalysisRequest",
    fields={
        "resume": serializers.FileField(),
        "job_role": serializers.CharField(required=False, allow_blank=True),
        "job_description": serializers.CharField(required=False, allow_blank=True),
    },
)

InterviewFeedbackRequestSerializer = inline_serializer(
    name="InterviewFeedbackRequest",
    fields={
        "question": serializers.CharField(),
        "answer_text": serializers.CharField(),
        "role": serializers.CharField(required=False, allow_blank=True),
    },
)

InterviewFeedbackResponseSerializer = inline_serializer(
    name="InterviewFeedbackResponse",
    fields={
        "success": serializers.BooleanField(),
        "data": serializers.DictField(),
    },
)

GenerateQuestionsRequestSerializer = inline_serializer(
    name="GenerateQuestionsRequest",
    fields={
        "category": serializers.CharField(required=False),
        "domain": serializers.CharField(required=False, allow_blank=True),
        "role": serializers.CharField(required=False, allow_blank=True),
        "count": serializers.IntegerField(required=False),
    },
)

GenerateQuestionsResponseSerializer = inline_serializer(
    name="GenerateQuestionsResponse",
    fields={
        "success": serializers.BooleanField(),
        "count": serializers.IntegerField(),
        "data": serializers.ListField(child=serializers.DictField()),
    },
)

StatsResponseSerializer = inline_serializer(
    name="StatsResponse",
    fields={
        "success": serializers.BooleanField(),
        "data": serializers.DictField(),
    },
)
