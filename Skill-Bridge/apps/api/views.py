"""REST API viewsets and AI action endpoints."""

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Count, Model, QuerySet
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import Role
from apps.assessments.models import Assessment, AssessmentAnswer, AssessmentAttempt, Question
from apps.core.models import AuditLog, Course, Enrollment, Notification, Skill
from apps.core.services.ai import (
    generate_interview_feedback,
    generate_practice_questions,
)
from apps.core.services.analytics import admin_stats, placement_stats, student_stats
from apps.core.services.audit import log_action
from apps.interviews.models import InterviewQuestion, InterviewSession
from apps.mentors.models import MentorAssignment, MentorFeedback, MentoringSession, MentorTask
from apps.opportunities.models import Internship, Job, JobApplication, SavedOpportunity
from apps.placements.models import PlacementEligibility, PlacementOfficerProfile
from apps.placements.reports import export_csv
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
from apps.students.services import run_gap_analysis, run_resume_analysis, run_roadmap_generation

from . import serializers as s
from .permissions import IsAdmin, IsMentor, IsOwnerOrStaff, IsPlacementStaff, IsStudent

User = get_user_model()


def json_safe(value):
    if isinstance(value, Model):
        return {
            (field.attname if field.is_relation else field.name): getattr(
                value, field.attname if field.is_relation else field.name
            )
            for field in value._meta.concrete_fields
        }
    if isinstance(value, QuerySet):
        return [json_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def student_of(request):
    if not request.user.is_authenticated or request.user.role != Role.STUDENT:
        raise PermissionDenied("Only students can perform this action.")
    profile = getattr(request.user, "student_profile", None)
    if not profile:
        raise PermissionDenied("A student profile is required for this action.")
    return profile


def mentor_of(request):
    profile = getattr(request.user, "mentor_profile", None)
    if not profile:
        raise PermissionDenied("A mentor profile is required for this action.")
    return profile


def require_active_mentor_assignment(mentor, student):
    if not student or not MentorAssignment.objects.filter(mentor=mentor, student=student, status="active").exists():
        raise PermissionDenied("Only active mentor assignments can be managed.")


class OwnerQuerysetMixin:
    """Scope student-owned records to the current student; staff may read all."""

    student_field = "student"

    def scoped(self, request, queryset):
        if request.user.is_superuser or request.user.role in {Role.ADMIN, Role.PLACEMENT, Role.MENTOR}:
            return queryset
        profile = getattr(request.user, "student_profile", None)
        if not profile:
            return queryset.none()
        return queryset.filter(**{self.student_field: profile})


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = s.UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = User.objects.all().order_by("-created_at")
    filterset_fields = ["role", "is_active", "department"]
    search_fields = ["email", "full_name", "department"]

    def get_serializer_class(self):
        if self.action == "create":
            return s.UserRegistrationSerializer
        return s.UserSerializer


class StudentProfileViewSet(viewsets.ModelViewSet):
    serializer_class = s.StudentProfileSerializer
    permission_classes = [IsAuthenticated]
    queryset = StudentProfile.objects.select_related("user").all()
    filterset_fields = ["department", "graduation_year", "status"]
    search_fields = ["user__full_name", "user__email", "career_interests"]

    def get_queryset(self):
        return OwnerQuerysetMixin().scoped(self.request, super().get_queryset())

    def perform_create(self, serializer):
        if self.request.user.role not in {Role.ADMIN, Role.PLACEMENT}:
            raise PermissionDenied("Only staff can create student profiles directly.")
        serializer.save(user_id=self.request.data.get("user"))

    def get_permissions(self):
        if self.action in {"create", "destroy"}:
            return [IsAuthenticated(), IsPlacementStaff()]
        return [IsAuthenticated(), IsOwnerOrStaff()]


class MentorProfileViewSet(viewsets.ModelViewSet):
    serializer_class = s.MentorProfileSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    queryset = MentorProfile.objects.select_related("user").all()

    def get_queryset(self):
        if self.request.user.role in {Role.ADMIN, Role.PLACEMENT}:
            return super().get_queryset()
        if self.request.user.role == Role.MENTOR:
            return super().get_queryset().filter(user=self.request.user)
        return super().get_queryset().none()

    def perform_create(self, serializer):
        if self.request.user.role != Role.ADMIN:
            raise PermissionDenied("Only administrators can create mentor profiles.")
        serializer.save(user_id=self.request.data.get("user"))


class PlacementOfficerProfileViewSet(viewsets.ModelViewSet):
    serializer_class = s.PlacementOfficerProfileSerializer
    permission_classes = [IsAuthenticated, IsPlacementStaff]
    queryset = PlacementOfficerProfile.objects.select_related("user").all()


class SkillViewSet(viewsets.ModelViewSet):
    serializer_class = s.SkillSerializer
    queryset = Skill.objects.all()
    filterset_fields = ["category"]
    search_fields = ["name", "description"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsAdmin()]
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsAuthenticated()]


class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = s.CourseSerializer
    queryset = Course.objects.prefetch_related("skills").all()
    filterset_fields = ["level", "domain", "is_active"]
    search_fields = ["title", "provider", "domain"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsAdmin()]
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsAuthenticated()]


class StudentOwnedViewSet(OwnerQuerysetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]

    def get_queryset(self):
        queryset = super().get_queryset()
        return self.scoped(self.request, queryset)

    def perform_create(self, serializer):
        serializer.save(student=student_of(self.request))


class StudentSkillViewSet(StudentOwnedViewSet):
    serializer_class = s.StudentSkillSerializer
    queryset = StudentSkill.objects.select_related("skill", "student").all()
    filterset_fields = ["level", "mentor_verified", "skill"]

    def perform_update(self, serializer):
        if "mentor_verified" in self.request.data and self.request.user.role != Role.MENTOR:
            raise PermissionDenied("Only mentors can verify skills.")
        serializer.save()


class EnrollmentViewSet(StudentOwnedViewSet):
    serializer_class = s.EnrollmentSerializer
    queryset = Enrollment.objects.select_related("course").all()
    filterset_fields = ["status", "course"]


class CareerGoalViewSet(StudentOwnedViewSet):
    serializer_class = s.CareerGoalSerializer
    queryset = CareerGoal.objects.all()
    filterset_fields = ["priority", "domain"]
    search_fields = ["target_role", "domain", "target_company"]


class CareerRoadmapViewSet(StudentOwnedViewSet):
    serializer_class = s.CareerRoadmapSerializer
    queryset = CareerRoadmap.objects.prefetch_related("tasks").all()
    filterset_fields = ["status", "target_role", "domain"]

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsStudent])
    def regenerate(self, request, pk=None):
        roadmap = self.get_object()
        new_roadmap = run_roadmap_generation(
            roadmap.student,
            roadmap.domain,
            roadmap.target_role,
            roadmap.experience_level,
            roadmap.hours_per_day,
            roadmap.duration_weeks,
            roadmap.goal,
        )
        log_action(request.user, "AI_ANALYSIS", "CareerRoadmap", new_roadmap.pk, "Regenerated via API", request)
        return Response(s.CareerRoadmapSerializer(new_roadmap).data, status=status.HTTP_201_CREATED)


class RoadmapTaskViewSet(StudentOwnedViewSet):
    serializer_class = s.RoadmapTaskSerializer
    queryset = RoadmapTask.objects.select_related("roadmap").all()
    filterset_fields = ["roadmap", "week", "category", "is_completed"]

    def scoped(self, request, queryset):
        if request.user.role in {Role.ADMIN, Role.PLACEMENT, Role.MENTOR}:
            return queryset
        return queryset.filter(roadmap__student=getattr(request.user, "student_profile", None))

    def perform_create(self, serializer):
        roadmap_id = self.request.data.get("roadmap")
        owned = CareerRoadmap.objects.filter(pk=roadmap_id, student=student_of(self.request)).first()
        if not owned:
            raise PermissionDenied("Roadmap not found or not owned by you.")
        serializer.save(roadmap=owned)


class ProjectViewSet(StudentOwnedViewSet):
    serializer_class = s.ProjectSerializer
    queryset = Project.objects.all()
    filterset_fields = ["is_featured"]


class CertificationViewSet(StudentOwnedViewSet):
    serializer_class = s.CertificationSerializer
    queryset = Certification.objects.all()


class LearningTaskViewSet(StudentOwnedViewSet):
    serializer_class = s.LearningTaskSerializer
    queryset = LearningTask.objects.all()
    filterset_fields = ["status", "skill"]


class SkillAssessmentResultViewSet(StudentOwnedViewSet):
    serializer_class = s.SkillAssessmentResultSerializer
    queryset = SkillAssessmentResult.objects.select_related("skill").all()
    filterset_fields = ["skill"]
    ordering = ["-taken_at"]


class ResumeViewSet(StudentOwnedViewSet):
    serializer_class = s.ResumeSerializer
    queryset = Resume.objects.all()

    def perform_create(self, serializer):
        uploaded = serializer.validated_data["file"]
        serializer.save(student=student_of(self.request), original_name=uploaded.name)


class ResumeAnalysisViewSet(StudentOwnedViewSet):
    serializer_class = s.ResumeAnalysisSerializer
    queryset = ResumeAnalysis.objects.all()
    filterset_fields = ["engine", "resume"]
    ordering = ["-created_at"]


class SkillGapAnalysisViewSet(StudentOwnedViewSet):
    serializer_class = s.SkillGapAnalysisSerializer
    queryset = SkillGapAnalysis.objects.all()
    filterset_fields = ["target_role", "engine"]
    ordering = ["-created_at"]


class JobViewSet(viewsets.ModelViewSet):
    serializer_class = s.JobSerializer
    queryset = Job.objects.prefetch_related("skills").all()
    filterset_fields = ["company", "employment_type", "work_mode", "location", "is_active"]
    search_fields = ["title", "company", "location", "description", "skills__name"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsPlacementStaff()]
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(posted_by=self.request.user)


class InternshipViewSet(viewsets.ModelViewSet):
    serializer_class = s.InternshipSerializer
    queryset = Internship.objects.prefetch_related("skills").all()
    filterset_fields = ["company", "work_mode", "location", "is_paid", "is_active"]
    search_fields = ["title", "company", "location", "description", "skills__name"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsPlacementStaff()]
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(posted_by=self.request.user)


class JobApplicationViewSet(StudentOwnedViewSet):
    serializer_class = s.JobApplicationSerializer
    queryset = JobApplication.objects.select_related("student", "content_type").all()
    filterset_fields = ["status"]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["content_type"] = self.request.data.get("content_type") if self.request.method == "POST" else None
        return context

    def perform_create(self, serializer):
        kind = self.request.data.get("content_type")
        model = Job if kind == "job" else Internship
        ctype = ContentType.objects.get_for_model(model)
        status_value = self.request.data.get("status", JobApplication.Status.INTERESTED)
        if status_value not in dict(JobApplication.Status.choices):
            raise ValidationError({"status": "Invalid application status."})
        if JobApplication.objects.filter(
            student=student_of(self.request), content_type=ctype, object_id=serializer.validated_data["object_id"]
        ).exists():
            raise ValidationError("An application for this opportunity already exists. Update its status instead.")
        serializer.save(
            student=student_of(self.request),
            content_type=ctype,
            status=status_value,
            application_date=timezone.localdate() if status_value == JobApplication.Status.APPLIED else None,
        )


class SavedOpportunityViewSet(StudentOwnedViewSet):
    serializer_class = s.SavedOpportunitySerializer
    queryset = SavedOpportunity.objects.all()

    def perform_create(self, serializer):
        kind = self.request.data.get("content_type")
        model = Job if kind == "job" else Internship
        if not model.objects.filter(pk=self.request.data.get("object_id")).exists():
            raise ValidationError("Opportunity not found.")
        serializer.save(student=student_of(self.request), content_type=ContentType.objects.get_for_model(model))


class AssessmentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.AssessmentSerializer
    queryset = Assessment.objects.annotate(question_count=Count("questions")).all()
    filterset_fields = ["category", "is_active"]
    search_fields = ["title", "description"]

    def get_permissions(self):
        if self.action == "start":
            return [IsAuthenticated(), IsStudent()]
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [IsAuthenticated(), IsAdmin()]

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsStudent])
    def start(self, request, pk=None):
        assessment = self.get_object()
        if not assessment.is_active or not assessment.questions.filter(is_active=True).exists():
            raise ValidationError("Assessment is not available.")
        attempt = AssessmentAttempt.objects.create(student=student_of(request), assessment=assessment)
        return Response(s.AssessmentAttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)


class QuestionViewSet(viewsets.ModelViewSet):
    serializer_class = s.QuestionSerializer
    queryset = Question.objects.all()
    filterset_fields = ["assessment", "difficulty", "is_active"]
    permission_classes = [IsAuthenticated, IsAdmin]


class AssessmentAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.AssessmentAttemptSerializer
    queryset = AssessmentAttempt.objects.select_related("assessment").prefetch_related("answers__question").all()
    filterset_fields = ["status", "assessment"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role in {Role.ADMIN, Role.PLACEMENT, Role.MENTOR}:
            return qs
        return qs.filter(student=getattr(self.request.user, "student_profile", None))

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsStudent])
    def submit(self, request, pk=None):
        attempt = self.get_object()
        profile = getattr(request.user, "student_profile", None)
        if not profile or attempt.student != profile:
            raise PermissionDenied("You cannot submit this attempt.")
        if attempt.status != AssessmentAttempt.Status.IN_PROGRESS:
            raise ValidationError("This attempt is already submitted.")
        if timezone.now() >= attempt.deadline:
            attempt.status = AssessmentAttempt.Status.EXPIRED
            attempt.submitted_at = timezone.now()
            attempt.save()
            raise ValidationError("The assessment deadline has passed.")

        answers = request.data.get("answers", [])
        if not isinstance(answers, list):
            raise ValidationError({"answers": "Expected a list of answers."})
        with transaction.atomic():
            for item in answers:
                if not isinstance(item, dict) or "question" not in item:
                    continue
                question = Question.objects.filter(pk=item["question"], assessment=attempt.assessment).first()
                if not question:
                    continue
                selected = str(item.get("selected_choice", "")).upper()
                answer, _ = AssessmentAnswer.objects.get_or_create(attempt=attempt, question=question)
                answer.selected_choice = selected if selected in "ABCD" else ""
                answer.is_correct = answer.selected_choice == question.correct_choice
                answer.marked_for_review = bool(item.get("marked_for_review", False))
                answer.save()
            questions = attempt.assessment.questions.filter(is_active=True)
            attempt.max_score = sum(q.marks for q in questions)
            attempt.score = sum(
                q.marks
                for q in questions
                if AssessmentAnswer.objects.filter(attempt=attempt, question=q, is_correct=True).exists()
            )
            attempt.status = AssessmentAttempt.Status.COMPLETED
            attempt.submitted_at = timezone.now()
            attempt.save()
        log_action(request.user, "ASSESSMENT_SUBMIT", "AssessmentAttempt", attempt.pk, "API submission", request)
        return Response(s.AssessmentAttemptSerializer(attempt).data)


class InterviewQuestionViewSet(viewsets.ModelViewSet):
    serializer_class = s.InterviewQuestionSerializer
    queryset = InterviewQuestion.objects.all()
    filterset_fields = ["category", "domain", "difficulty", "is_ai_generated"]
    search_fields = ["question", "domain", "role"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsPlacementStaff()]
        return [AllowAny()] if self.action in {"list", "retrieve"} else [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class InterviewSessionViewSet(StudentOwnedViewSet):
    serializer_class = s.InterviewSessionSerializer
    queryset = InterviewSession.objects.select_related("question").all()
    filterset_fields = ["feedback_type", "question__category"]

    @action(detail=False, methods=["post"], permission_classes=[IsAuthenticated, IsStudent])
    def practice(self, request):
        question_id = request.data.get("question")
        question = InterviewQuestion.objects.filter(pk=question_id).first() if question_id else None
        prompt = request.data.get("prompt") or (question.question if question else "")
        answer = request.data.get("answer_text", "")
        if len(answer.strip()) < 10 or not prompt:
            raise ValidationError("A question and an answer of at least 10 characters are required.")
        feedback = generate_interview_feedback(prompt, answer, request.data.get("role_context", ""))
        session = InterviewSession.objects.create(
            student=student_of(request),
            question=question,
            prompt="" if question else prompt,
            answer_text=answer,
            ai_feedback=feedback,
            score=feedback["score"],
            duration_seconds=int(request.data.get("duration_seconds") or 0),
        )
        return Response(s.InterviewSessionSerializer(session).data, status=status.HTTP_201_CREATED)


class MentorAssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = s.MentorAssignmentSerializer
    queryset = MentorAssignment.objects.select_related("mentor", "student").all()
    filterset_fields = ["status", "mentor", "student"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == Role.MENTOR:
            return qs.filter(mentor__user=user)
        if user.role == Role.STUDENT:
            return qs.filter(student=getattr(user, "student_profile", None))
        if user.role not in {Role.ADMIN, Role.PLACEMENT}:
            return qs.none()
        return qs

    def perform_create(self, serializer):
        if self.request.user.role != Role.MENTOR:
            raise PermissionDenied("Only mentors can create assignments.")
        serializer.save(mentor=mentor_of(self.request), assigned_by=self.request.user)


class MentorTaskViewSet(viewsets.ModelViewSet):
    serializer_class = s.MentorTaskSerializer
    queryset = MentorTask.objects.all()
    filterset_fields = ["status", "student", "mentor"]
    permission_classes = [IsAuthenticated, IsMentor]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == Role.MENTOR:
            return qs.filter(mentor__user=self.request.user)
        return qs

    def perform_create(self, serializer):
        mentor = mentor_of(self.request)
        require_active_mentor_assignment(mentor, serializer.validated_data.get("student"))
        serializer.save(mentor=mentor)

    def perform_update(self, serializer):
        mentor = mentor_of(self.request)
        require_active_mentor_assignment(mentor, serializer.validated_data.get("student", serializer.instance.student))
        serializer.save(mentor=mentor)


class MentorFeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = s.MentorFeedbackSerializer
    queryset = MentorFeedback.objects.all()
    filterset_fields = ["student", "rating"]
    permission_classes = [IsAuthenticated, IsMentor]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == Role.MENTOR:
            return qs.filter(mentor__user=self.request.user)
        return qs

    def _validated_mentor(self, serializer):
        mentor = mentor_of(self.request)
        student = serializer.validated_data.get("student", getattr(serializer.instance, "student", None))
        require_active_mentor_assignment(mentor, student)
        task = serializer.validated_data.get("task", getattr(serializer.instance, "task", None))
        if task and task.mentor != mentor:
            raise PermissionDenied("You cannot reference another mentor's task.")
        return mentor

    def perform_create(self, serializer):
        serializer.save(mentor=self._validated_mentor(serializer))

    def perform_update(self, serializer):
        serializer.save(mentor=self._validated_mentor(serializer))


class MentoringSessionViewSet(viewsets.ModelViewSet):
    serializer_class = s.MentoringSessionSerializer
    queryset = MentoringSession.objects.all()
    filterset_fields = ["status", "mentor", "student"]
    permission_classes = [IsAuthenticated, IsMentor]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == Role.MENTOR:
            return qs.filter(mentor__user=self.request.user)
        return qs

    def perform_create(self, serializer):
        mentor = mentor_of(self.request)
        require_active_mentor_assignment(mentor, serializer.validated_data.get("student"))
        serializer.save(mentor=mentor)

    def perform_update(self, serializer):
        mentor = mentor_of(self.request)
        require_active_mentor_assignment(mentor, serializer.validated_data.get("student", serializer.instance.student))
        serializer.save(mentor=mentor)


class PlacementEligibilityViewSet(viewsets.ModelViewSet):
    serializer_class = s.PlacementEligibilitySerializer
    queryset = PlacementEligibility.objects.select_related("student").all()
    filterset_fields = ["is_eligible", "student"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == Role.STUDENT:
            return qs.filter(student=getattr(user, "student_profile", None))
        return qs

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), IsPlacementStaff()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(reviewed_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(reviewed_by=self.request.user)


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = s.NotificationSerializer
    queryset = Notification.objects.all()
    filterset_fields = ["is_read", "kind"]
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def perform_create(self, serializer):
        if self.request.user.role not in {Role.ADMIN, Role.PLACEMENT, Role.MENTOR}:
            raise PermissionDenied("Only staff can create notifications.")
        serializer.save(user_id=self.request.data.get("user"))

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"success": True, "message": "All notifications marked as read."})


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = s.AuditLogSerializer
    queryset = AuditLog.objects.select_related("user").all()
    filterset_fields = ["action", "resource", "user"]
    search_fields = ["description", "resource", "user__email"]
    permission_classes = [IsAuthenticated, IsAdmin]


@extend_schema(request=s.GapAnalysisRequestSerializer, responses=s.SkillGapAnalysisSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated, IsStudent])
def ai_skill_gap(request):
    role = str(request.data.get("target_role", "")).strip()
    domain = str(request.data.get("domain", "")).strip()
    if not role:
        raise ValidationError({"target_role": "This field is required."})
    analysis = run_gap_analysis(student_of(request), role, domain)
    log_action(request.user, "AI_ANALYSIS", "SkillGapAnalysis", analysis.pk, role, request)
    return Response(s.SkillGapAnalysisSerializer(analysis).data, status=status.HTTP_201_CREATED)


@extend_schema(request=s.RoadmapRequestSerializer, responses=s.CareerRoadmapSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated, IsStudent])
def ai_roadmap(request):
    role = str(request.data.get("target_role", "")).strip()
    if not role:
        raise ValidationError({"target_role": "This field is required."})
    try:
        hours = int(request.data.get("hours_per_day", 2))
        weeks = int(request.data.get("duration_weeks", 8))
    except (ValueError, TypeError) as exc:
        raise ValidationError("hours_per_day and duration_weeks must be integers.") from exc
    if not 1 <= hours <= 12 or not 1 <= weeks <= 52:
        raise ValidationError("hours_per_day must be 1-12 and duration_weeks 1-52.")
    goal = CareerGoal.objects.filter(pk=request.data.get("goal"), student=student_of(request)).first()
    roadmap = run_roadmap_generation(
        student_of(request),
        str(request.data.get("domain", "")) or role,
        role,
        str(request.data.get("experience_level", "beginner")),
        hours,
        weeks,
        goal,
    )
    log_action(request.user, "AI_ANALYSIS", "CareerRoadmap", roadmap.pk, role, request)
    return Response(s.CareerRoadmapSerializer(roadmap).data, status=status.HTTP_201_CREATED)


@extend_schema(request=s.ResumeAnalysisRequestSerializer, responses=s.ResumeAnalysisSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated, IsStudent])
def ai_resume(request):
    uploaded = request.FILES.get("resume")
    if not uploaded:
        raise ValidationError({"resume": "Resume file is required."})
    try:
        analysis = run_resume_analysis(
            student_of(request),
            uploaded,
            str(request.data.get("job_role", "")),
            str(request.data.get("job_description", "")),
        )
    except ValueError as exc:
        raise ValidationError({"resume": str(exc)}) from exc
    log_action(request.user, "UPLOAD", "ResumeAnalysis", analysis.pk, "API upload", request)
    return Response(s.ResumeAnalysisSerializer(analysis).data, status=status.HTTP_201_CREATED)


@extend_schema(request=s.InterviewFeedbackRequestSerializer, responses=s.InterviewFeedbackResponseSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated, IsStudent])
def ai_interview_feedback(request):
    answer = str(request.data.get("answer_text", ""))
    question = str(request.data.get("question", ""))
    if len(answer.strip()) < 10 or not question:
        raise ValidationError("A question and answer of at least 10 characters are required.")
    feedback = generate_interview_feedback(question, answer, str(request.data.get("role", "")))
    return Response({"success": True, "data": feedback})


@extend_schema(request=s.GenerateQuestionsRequestSerializer, responses=s.GenerateQuestionsResponseSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def ai_generate_questions(request):
    category = request.data.get("category", "technical")
    if category not in {"technical", "hr", "domain"}:
        raise ValidationError({"category": "Invalid category."})
    items = generate_practice_questions(
        category,
        str(request.data.get("domain", "")),
        str(request.data.get("role", "")),
        int(request.data.get("count", 3) or 3),
    )
    return Response({"success": True, "count": len(items), "data": items})


@extend_schema(responses=s.StatsResponseSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_stats(request):
    if request.user.role == Role.STUDENT:
        return Response({"success": True, "data": json_safe(student_stats(student_of(request)))})
    if request.user.role == Role.MENTOR:
        from apps.core.services.analytics import mentor_stats

        return Response({"success": True, "data": json_safe(mentor_stats(mentor_of(request)))})
    if request.user.role in {Role.PLACEMENT, Role.ADMIN}:
        return Response({"success": True, "data": json_safe(placement_stats(request.user))})
    raise PermissionDenied("Unsupported role.")


@extend_schema(responses=s.StatsResponseSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated, IsAdmin])
def admin_dashboard_stats(request):
    return Response({"success": True, "data": json_safe(admin_stats())})


@extend_schema(responses=s.StatsResponseSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated, IsPlacementStaff])
def placement_report_api(request):
    if request.query_params.get("export") == "csv":
        return export_csv()
    return Response({"success": True, "data": json_safe(placement_stats(request.user))})


class TokenPairView(TokenObtainPairView):
    permission_classes = [AllowAny]


class TokenRefreshViewSet(TokenRefreshView):
    permission_classes = [AllowAny]
