"""REST API routes (JWT auth, module viewsets and AI actions)."""

from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from . import views

app_name = "api"

router = DefaultRouter()
router.register("users", views.UserViewSet, basename="user")
router.register("student-profiles", views.StudentProfileViewSet, basename="student-profile")
router.register("mentor-profiles", views.MentorProfileViewSet, basename="mentor-profile")
router.register("placement-profiles", views.PlacementOfficerProfileViewSet, basename="placement-profile")
router.register("skills", views.SkillViewSet, basename="skill")
router.register("courses", views.CourseViewSet, basename="course")
router.register("student-skills", views.StudentSkillViewSet, basename="student-skill")
router.register("enrollments", views.EnrollmentViewSet, basename="enrollment")
router.register("career-goals", views.CareerGoalViewSet, basename="career-goal")
router.register("roadmaps", views.CareerRoadmapViewSet, basename="roadmap")
router.register("roadmap-tasks", views.RoadmapTaskViewSet, basename="roadmap-task")
router.register("projects", views.ProjectViewSet, basename="project")
router.register("certifications", views.CertificationViewSet, basename="certification")
router.register("learning-tasks", views.LearningTaskViewSet, basename="learning-task")
router.register("skill-assessments", views.SkillAssessmentResultViewSet, basename="skill-assessment")
router.register("resumes", views.ResumeViewSet, basename="resume")
router.register("resume-analyses", views.ResumeAnalysisViewSet, basename="resume-analysis")
router.register("skill-gap-analyses", views.SkillGapAnalysisViewSet, basename="skill-gap-analysis")
router.register("jobs", views.JobViewSet, basename="job")
router.register("internships", views.InternshipViewSet, basename="internship")
router.register("applications", views.JobApplicationViewSet, basename="application")
router.register("saved-opportunities", views.SavedOpportunityViewSet, basename="saved-opportunity")
router.register("assessments", views.AssessmentViewSet, basename="assessment")
router.register("questions", views.QuestionViewSet, basename="question")
router.register("attempts", views.AssessmentAttemptViewSet, basename="attempt")
router.register("interview-questions", views.InterviewQuestionViewSet, basename="interview-question")
router.register("interview-sessions", views.InterviewSessionViewSet, basename="interview-session")
router.register("mentor-assignments", views.MentorAssignmentViewSet, basename="mentor-assignment")
router.register("mentor-tasks", views.MentorTaskViewSet, basename="mentor-task")
router.register("mentor-feedback", views.MentorFeedbackViewSet, basename="mentor-feedback")
router.register("mentoring-sessions", views.MentoringSessionViewSet, basename="mentoring-session")
router.register("placement-eligibility", views.PlacementEligibilityViewSet, basename="placement-eligibility")
router.register("notifications", views.NotificationViewSet, basename="notification")
router.register("audit-logs", views.AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("token/", views.TokenPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", views.TokenRefreshViewSet.as_view(), name="token_refresh"),
    path("ai/skill-gap/", views.ai_skill_gap, name="ai_skill_gap"),
    path("ai/roadmap/", views.ai_roadmap, name="ai_roadmap"),
    path("ai/resume/", views.ai_resume, name="ai_resume"),
    path("ai/interview-feedback/", views.ai_interview_feedback, name="ai_interview_feedback"),
    path("ai/generate-questions/", views.ai_generate_questions, name="ai_generate_questions"),
    path("stats/me/", views.my_stats, name="my_stats"),
    path("stats/admin/", views.admin_dashboard_stats, name="admin_stats"),
    path("reports/placement/", views.placement_report_api, name="placement_report"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="api:schema"), name="docs"),
    path("", include(router.urls)),
]
